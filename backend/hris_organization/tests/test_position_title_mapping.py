"""Targeted tests for Phase 3A Feature 4: PositionTitleMapping."""

from django.core.exceptions import ValidationError
from django.test import TestCase

from base.models import Company, Department, JobPosition

from hris_organization.models import Group, JobTitle, PositionTitleMapping, Section
from hris_organization.services import (
    save_group,
    save_job_title,
    save_position_title_mapping,
    save_section,
)


class PositionTitleMappingTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(company="A Co", address="Addr A")
        self.company_b = Company.objects.create(company="B Co", address="Addr B")
        self.department = Department.objects.create(department="Engineering")
        self.department.company_id.set([self.company_a, self.company_b])
        self.section = save_section(
            Section(name="Platform", department_id=self.department),
            company_ids=[self.company_a.id, self.company_b.id],
        )
        self.group = save_group(
            Group(name="Backend", section_id=self.section),
            company_ids=[self.company_a.id, self.company_b.id],
        )
        self.job_title = save_job_title(
            JobTitle(name="Engineer", group_id=self.group),
            company_ids=[self.company_a.id],
        )
        self.position = JobPosition.objects.create(
            job_position="Engineer Seat", department_id=self.department
        )
        self.position.company_id.set([self.company_a.id])

    def test_mapping_saves_with_compatible_department_and_company(self):
        mapping = save_position_title_mapping(
            PositionTitleMapping(job_position=self.position, job_title=self.job_title)
        )
        self.assertEqual(mapping.job_title, self.job_title)
        self.position.refresh_from_db()
        self.assertEqual(self.position.job_position, "Engineer Seat")
        self.assertEqual(
            set(self.position.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

    def test_mapping_rejects_department_mismatch(self):
        other_department = Department.objects.create(department="Finance")
        other_department.company_id.set([self.company_a.id])
        other_position = JobPosition.objects.create(
            job_position="Finance Seat", department_id=other_department
        )
        other_position.company_id.set([self.company_a.id])
        with self.assertRaises(ValidationError):
            save_position_title_mapping(
                PositionTitleMapping(
                    job_position=other_position, job_title=self.job_title
                )
            )

    def test_mapping_rejects_company_scope_not_within_position(self):
        self.position.company_id.set([self.company_b.id])
        with self.assertRaises(ValidationError):
            save_position_title_mapping(
                PositionTitleMapping(
                    job_position=self.position, job_title=self.job_title
                )
            )

    def test_mapping_uses_department_company_fallback_when_position_scope_empty(self):
        self.position.company_id.clear()
        mapping = save_position_title_mapping(
            PositionTitleMapping(job_position=self.position, job_title=self.job_title)
        )
        self.assertEqual(mapping.job_title, self.job_title)

    def test_mapping_rejects_second_title_for_same_position(self):
        other_title = save_job_title(
            JobTitle(name="Lead", group_id=self.group),
            company_ids=[self.company_a.id],
        )
        save_position_title_mapping(
            PositionTitleMapping(job_position=self.position, job_title=self.job_title)
        )
        with self.assertRaises(ValidationError):
            save_position_title_mapping(
                PositionTitleMapping(job_position=self.position, job_title=other_title)
            )
