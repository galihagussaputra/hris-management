"""Tests for company weekly offs and multi-day holiday ranges."""

from datetime import date, timedelta

from django.test import TestCase
from django.utils import translation

from attendance.methods.utils import attendance_day_checking
from attendance.tests.fixtures import HolidayFixtureMixin
from base.models import Holidays


class TestCompanyLeaveAndRange(HolidayFixtureMixin, TestCase):
    def test_sunday_company_leave_zeroes_minimum_hour(self):
        from base.models import CompanyLeaves

        # A fixed Sunday and the Monday after it. The fixture holidays always fall on the
        # 1st of a month, so these two dates can never collide with them, whatever day
        # the suite runs on.
        sunday = date(2024, 3, 10)
        assert sunday.weekday() == 6
        company_leave = CompanyLeaves.objects.create(
            based_on_week=None,
            based_on_week_day="6",
        )
        company_leave.company_id.set([self.company])
        self.assertEqual(
            attendance_day_checking(str(sunday), "08:00"),
            "00:00",
        )
        monday = sunday + timedelta(days=1)
        self.assertEqual(
            attendance_day_checking(str(monday), "08:00"),
            "08:00",
        )

    def test_sunday_weekly_off_is_locale_independent(self):
        """A Sunday weekly off must work with Indonesian and English active."""
        from base.models import CompanyLeaves

        company_leave = CompanyLeaves.objects.create(
            based_on_week=None,
            based_on_week_day="6",
        )
        company_leave.company_id.set([self.company])
        sunday = date(2024, 3, 10)
        monday = sunday + timedelta(days=1)
        for language in ("id", "en"):
            with self.subTest(language=language), translation.override(language):
                self.assertEqual(attendance_day_checking(str(sunday), "08:00"), "00:00")
                self.assertEqual(attendance_day_checking(str(monday), "08:00"), "08:00")

    def test_non_sunday_weekly_off_is_locale_independent(self):
        """Other weekdays keep their stored numeric code in every locale."""
        from base.models import CompanyLeaves

        company_leave = CompanyLeaves.objects.create(
            based_on_week=None,
            based_on_week_day="2",  # Wednesday
        )
        company_leave.company_id.set([self.company])
        wednesday = date(2024, 3, 13)
        assert wednesday.weekday() == 2
        other_day = wednesday + timedelta(days=1)
        for language in ("id", "en"):
            with self.subTest(language=language), translation.override(language):
                self.assertEqual(
                    attendance_day_checking(str(wednesday), "08:00"), "00:00"
                )
                self.assertEqual(
                    attendance_day_checking(str(other_day), "08:00"), "08:00"
                )

    def test_week_scoped_sunday_weekly_off_under_indonesian_locale(self):
        """The based_on_week branch uses the same locale-independent weekday."""
        from base.models import CompanyLeaves

        company_leave = CompanyLeaves.objects.create(
            based_on_week="1",
            based_on_week_day="6",
        )
        company_leave.company_id.set([self.company])
        second_week_sunday = date(2024, 3, 10)
        first_week_sunday = date(2024, 3, 3)
        with translation.override("id"):
            self.assertEqual(
                attendance_day_checking(str(second_week_sunday), "08:00"), "00:00"
            )
            self.assertEqual(
                attendance_day_checking(str(first_week_sunday), "08:00"), "08:00"
            )

    def test_multi_day_holiday_zeroes_middle_day(self):
        # A fixed three-day holiday, the 14th to the 16th: never the 1st of a month, so
        # neither it nor the day after can be one of the fixture holidays.
        start = date(2024, 5, 14)
        end = start + timedelta(days=2)
        Holidays.objects.create(
            name="Multi Day Holiday",
            start_date=start,
            end_date=end,
            is_specific=False,
            company_id=self.company,
        )
        middle = start + timedelta(days=1)
        outside = end + timedelta(days=1)
        self.assertEqual(attendance_day_checking(str(middle), "08:00"), "00:00")
        self.assertEqual(attendance_day_checking(str(outside), "08:00"), "08:00")
