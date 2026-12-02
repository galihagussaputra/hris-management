"""Targeted tests for Phase 3A Feature 3: JobLevel and Grade."""

from django.core.exceptions import ValidationError
from django.test import TestCase

from base.models import Company

from hris_organization.models import Grade, JobLevel
from hris_organization.services import save_grade, save_job_level


class JobLevelGradeTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(company="A Co", address="Addr A")
        self.company_b = Company.objects.create(company="B Co", address="Addr B")

    def test_job_level_requires_name_and_company_scope(self):
        with self.assertRaises(ValidationError):
            save_job_level(JobLevel(name=""), company_ids=[self.company_a.id])
        with self.assertRaises(ValidationError):
            save_job_level(JobLevel(name="Senior"), company_ids=[])

    def test_job_level_name_unique_within_company_scope(self):
        save_job_level(JobLevel(name="Senior", code="L3"), company_ids=[self.company_a.id])
        with self.assertRaises(ValidationError):
            save_job_level(JobLevel(name="Senior", code="L3B"), company_ids=[self.company_a.id])

    def test_job_level_code_unique_within_company_scope_when_provided(self):
        save_job_level(JobLevel(name="Senior", code="L3"), company_ids=[self.company_a.id])
        with self.assertRaises(ValidationError):
            save_job_level(JobLevel(name="Lead", code="L3"), company_ids=[self.company_a.id])

    def test_job_level_blank_code_allows_multiple(self):
        save_job_level(JobLevel(name="Senior", code=""), company_ids=[self.company_a.id])
        save_job_level(JobLevel(name="Lead", code=""), company_ids=[self.company_a.id])
        self.assertEqual(JobLevel.objects.count(), 2)

    def test_job_level_allows_same_name_in_different_company_scope(self):
        save_job_level(JobLevel(name="Senior", code="L3"), company_ids=[self.company_a.id])
        save_job_level(JobLevel(name="Senior", code="L3"), company_ids=[self.company_b.id])
        self.assertEqual(JobLevel.objects.count(), 2)

    def test_grade_requires_name_and_company_scope(self):
        with self.assertRaises(ValidationError):
            save_grade(Grade(name=""), company_ids=[self.company_a.id])
        with self.assertRaises(ValidationError):
            save_grade(Grade(name="G1"), company_ids=[])

    def test_grade_name_and_code_unique_within_company_scope(self):
        save_grade(Grade(name="G1", code="G1"), company_ids=[self.company_a.id])
        with self.assertRaises(ValidationError):
            save_grade(Grade(name="G1", code="G1X"), company_ids=[self.company_a.id])
        with self.assertRaises(ValidationError):
            save_grade(Grade(name="G1X", code="G1"), company_ids=[self.company_a.id])

    def test_grade_archive_is_active(self):
        grade = save_grade(Grade(name="G1"), company_ids=[self.company_a.id])
        grade.is_active = False
        grade.save(update_fields=["is_active"])
        grade.refresh_from_db()
        self.assertFalse(grade.is_active)
