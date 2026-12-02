"""Targeted tests for Phase 3A Feature 2: JobTitle."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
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
        with self.assertRaises(ValidationError):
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

    def test_job_title_null_code_is_normalized_to_blank(self):
        jt = save_job_title(
            JobTitle(name="Null Code", code=None, group_id=self.group),
            company_ids=[self.company_a.id],
        )
        jt.refresh_from_db()
        self.assertEqual(jt.code, "")

    def test_job_title_permissions_are_explicit(self):
        User = get_user_model()
        user = User.objects.create_user(username="jt-perm", password="test-password")
        other = User.objects.create_user(username="jt-no-perm", password="test-password")
        self.assertFalse(user.has_perm("hris_organization.view_jobtitle"))
        permission = Permission.objects.get(
            content_type__app_label="hris_organization", codename="view_jobtitle"
        )
        user.user_permissions.add(permission)
        user = User.objects.get(pk=user.pk)
        self.assertTrue(user.has_perm("hris_organization.view_jobtitle"))
        self.assertFalse(other.has_perm("hris_organization.view_jobtitle"))
