"""Targeted tests for Phase 3A Feature 1: Section and Group."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from base.models import Company, Department

from hris_organization.models import Group, Section
from hris_organization.services import save_group, save_section


class SectionGroupFoundationTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(company="A Co", address="Addr A")
        self.company_b = Company.objects.create(company="B Co", address="Addr B")
        self.department = Department.objects.create(department="Engineering")
        self.department.company_id.set([self.company_a, self.company_b])

    def test_section_requires_name_and_department(self):
        section = Section(name="", department_id=None)
        with self.assertRaises(ValidationError):
            save_section(section, company_ids=[self.company_a.id])

    def test_section_company_scope_must_be_subset_of_department(self):
        outside = Company.objects.create(company="Outside", address="Addr O")
        section = Section(name="Platform", department_id=self.department)
        with self.assertRaises(ValidationError):
            save_section(section, company_ids=[self.company_a.id, outside.id])

    def test_section_code_unique_within_department_when_provided(self):
        save_section(Section(name="S1", code="SEC", department_id=self.department), company_ids=[self.company_a.id])
        with self.assertRaises((IntegrityError, ValidationError)):
            save_section(Section(name="S2", code="SEC", department_id=self.department), company_ids=[self.company_a.id])

    def test_section_blank_code_allows_multiple(self):
        save_section(Section(name="S1", code="", department_id=self.department), company_ids=[self.company_a.id])
        save_section(Section(name="S2", code="", department_id=self.department), company_ids=[self.company_a.id])
        self.assertEqual(Section.objects.filter(department_id=self.department).count(), 2)

    def test_section_company_through_unique(self):
        section = save_section(Section(name="Platform", department_id=self.department), company_ids=[self.company_a.id])
        with self.assertRaises(IntegrityError):
            section.section_companies.create(section=section, company=self.company_a)

    def test_group_scope_must_be_subset_of_section(self):
        section = save_section(Section(name="Platform", department_id=self.department), company_ids=[self.company_a.id])
        group = Group(name="Backend", section_id=section)
        with self.assertRaises(ValidationError):
            save_group(group, company_ids=[self.company_b.id])

    def test_group_parent_protect(self):
        section = save_section(Section(name="Platform", department_id=self.department), company_ids=[self.company_a.id])
        save_group(Group(name="Backend", section_id=section), company_ids=[self.company_a.id])
        from django.db.models.deletion import ProtectedError

        with self.assertRaises(ProtectedError):
            section.delete()

    def test_section_parent_protect_from_department(self):
        save_section(Section(name="Platform", department_id=self.department), company_ids=[self.company_a.id])
        from django.db.models.deletion import ProtectedError

        with self.assertRaises(ProtectedError):
            self.department.delete()

    def test_archive_uses_is_active(self):
        section = save_section(Section(name="Platform", department_id=self.department), company_ids=[self.company_a.id])
        section.is_active = False
        section.save(update_fields=["is_active"])
        section.refresh_from_db()
        self.assertFalse(section.is_active)

    def test_section_blank_name_rejected(self):
        with self.assertRaises(ValidationError):
            save_section(
                Section(name="   ", department_id=self.department),
                company_ids=[self.company_a.id],
            )

    def test_section_null_code_is_normalized_to_blank(self):
        section = save_section(
            Section(name="Null Code", code=None, department_id=self.department),
            company_ids=[self.company_a.id],
        )
        section.refresh_from_db()
        self.assertEqual(section.code, "")

    def test_section_invalid_date_range_rejected(self):
        from datetime import date

        with self.assertRaises(ValidationError):
            save_section(
                Section(
                    name="Dated",
                    department_id=self.department,
                    effective_from=date(2026, 2, 1),
                    effective_to=date(2026, 1, 1),
                ),
                company_ids=[self.company_a.id],
            )

    def test_section_scope_remains_valid_after_update(self):
        company_c = Company.objects.create(company="C Co", address="Addr C")
        section = save_section(
            Section(name="Platform", department_id=self.department),
            company_ids=[self.company_a.id],
        )
        with self.assertRaises(ValidationError):
            save_section(section, company_ids=[company_c.id])
        section.refresh_from_db()
        self.assertEqual(
            set(section.company_id.values_list("id", flat=True)), {self.company_a.id}
        )
