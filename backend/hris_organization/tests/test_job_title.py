"""Targeted tests for Phase 3A Feature 2: JobTitle."""

from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from base.models import Company, Department

from hris_organization.models import Group, JobTitle, Section
from hris_organization.services import save_group, save_job_title, save_section


class JobTitleFoundationTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(company="A Co", address="Addr A")
        self.company_b = Company.objects.create(company="B Co", address="Addr B")
        self.department = Department.objects.create(department="Engineering")
        self.department.company_id.set([self.company_a, self.company_b])
        self.section = save_section(
            Section(name="Platform", department_id=self.department),
            company_ids=[self.company_a.id],
        )
        self.group = save_group(
            Group(name="Backend", section_id=self.section),
            company_ids=[self.company_a.id],
        )

    def test_job_title_requires_name_and_group(self):
        with self.assertRaises(ValidationError):
            save_job_title(JobTitle(name="Engineer", group_id=None), company_ids=[self.company_a.id])
        with self.assertRaises(ValidationError):
            save_job_title(JobTitle(name="", group_id=self.group), company_ids=[self.company_a.id])

    def test_job_title_company_scope_subset_of_group(self):
        with self.assertRaises(ValidationError):
            save_job_title(
                JobTitle(name="Engineer", group_id=self.group),
                company_ids=[self.company_b.id],
            )

    def test_job_title_code_unique_within_group_when_provided(self):
        save_job_title(JobTitle(name="Eng1", code="JT", group_id=self.group), company_ids=[self.company_a.id])
        with self.assertRaises((ValidationError, Exception)):
            save_job_title(JobTitle(name="Eng2", code="JT", group_id=self.group), company_ids=[self.company_a.id])

    def test_job_title_blank_code_allows_multiple(self):
        save_job_title(JobTitle(name="Eng1", code="", group_id=self.group), company_ids=[self.company_a.id])
        save_job_title(JobTitle(name="Eng2", code="", group_id=self.group), company_ids=[self.company_a.id])
        self.assertEqual(JobTitle.objects.filter(group_id=self.group).count(), 2)

    def test_group_protects_job_title(self):
        save_job_title(JobTitle(name="Engineer", group_id=self.group), company_ids=[self.company_a.id])
        with self.assertRaises(ProtectedError):
            self.group.delete()

    def test_job_title_archive_is_active(self):
        jt = save_job_title(JobTitle(name="Engineer", group_id=self.group), company_ids=[self.company_a.id])
        jt.is_active = False
        jt.save(update_fields=["is_active"])
        jt.refresh_from_db()
        self.assertFalse(jt.is_active)

    def test_job_title_company_through_unique(self):
        jt = save_job_title(JobTitle(name="Engineer", group_id=self.group), company_ids=[self.company_a.id])
        from django.db import IntegrityError

        with self.assertRaises(IntegrityError):
            jt.job_title_companies.create(job_title=jt, company=self.company_a)
