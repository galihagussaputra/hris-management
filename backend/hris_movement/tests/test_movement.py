from datetime import date, timedelta
import threading
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.db import connections
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient

from base.models import Company, Department, JobPosition
from employee.models import Employee, EmployeeWorkInformation
from hris_employee.models import EmployeeLifecycleStatus, EmployeeOrgAssignment, EmployeeReportingAssignment
from hris_employee.services import save_org_assignment, save_reporting_assignment, transition_lifecycle
from hris_organization.models import (
    Grade,
    Group,
    JobLevel,
    JobTitle,
    PositionTitleMapping,
    Section,
)
from hris_organization.services import (
    save_group,
    save_job_title,
    save_position_title_mapping,
    save_section,
)

from hris_movement.models import (
    EmployeeMovement,
    STATUS_APPLIED,
    STATUS_CANCELLED,
    STATUS_PENDING_ACTIVATION,
    STATUS_REJECTED,
)
from hris_movement.services import (
    apply_due_movements,
    apply_movement,
    approve_movement,
    cancel_movement,
    create_movement,
    reject_movement,
    submit_movement,
)

User = get_user_model()


class MovementScenario:
    """Shared fixture builder for movement tests.

    Kept as a plain mixin so it can be reused by both ``TestCase`` (rolled back
    per test) and ``TransactionTestCase`` (needed for real concurrent writes).
    """

    def setUp(self):
        self.company = Company.objects.create(company="Acme", is_active=True)
        self.company_b = Company.objects.create(company="Beta", is_active=True)
        self.dep = Department.objects.create(department="IT")
        self.dep.company_id.add(self.company)
        self.dep_b = Department.objects.create(department="HR")
        self.dep_b.company_id.add(self.company_b)
        self.pos = JobPosition.objects.create(department_id=self.dep, job_position="Dev")
        self.pos.company_id.add(self.company)
        self.pos2 = JobPosition.objects.create(
            department_id=self.dep, job_position="Lead Dev"
        )
        self.pos2.company_id.add(self.company)
        self.section = save_section(
            Section(name="Delivery", department_id=self.dep),
            company_ids=[self.company.id],
        )
        self.group = save_group(
            Group(name="Backend", section_id=self.section),
            company_ids=[self.company.id],
        )
        self.level = JobLevel.objects.create(name="L1")
        self.level.company_id.add(self.company)
        self.level2 = JobLevel.objects.create(name="L2")
        self.level2.company_id.add(self.company)
        self.grade = Grade.objects.create(name="G1")
        self.grade.company_id.add(self.company)
        self.grade2 = Grade.objects.create(name="G2")
        self.grade2.company_id.add(self.company)
        self.title = save_job_title(
            JobTitle(name="Engineer", group_id=self.group),
            company_ids=[self.company.id],
        )
        self.title2 = save_job_title(
            JobTitle(name="Senior Engineer", group_id=self.group),
            company_ids=[self.company.id],
        )
        save_position_title_mapping(
            PositionTitleMapping(job_position=self.pos, job_title=self.title)
        )

        self.emp = self._make_employee("Alice", "A", self.company, self.dep, self.pos)
        self.manager = self._make_employee("Bob", "B", self.company, self.dep, self.pos)
        self.reviewer = self._make_employee(
            "Dana", "D", self.company, self.dep, self.pos
        )
        self.other = self._make_employee("Eve", "E", self.company_b, self.dep_b, None)

        self.admin = User.objects.create_superuser(
            username="admin_mv", password="pass12345"
        )
        self.actor = User.objects.create_user(
            username="actor_mv", password="pass12345"
        )
        for perm in [
            "add_employeemovement",
            "change_employeemovement",
            "view_employeemovement",
            "approve_employeemovement",
        ]:
            self.actor.user_permissions.add(Permission.objects.get(codename=perm))

        save_org_assignment(
            self.emp,
            {
                "effective_from": date.today() - timedelta(days=30),
                "section": self.section,
                "group": self.group,
                "job_title": self.title,
                "job_level": self.level,
                "grade": self.grade,
            },
            actor=self.admin,
        )
        save_reporting_assignment(
            self.emp,
            self.manager,
            {"effective_from": date.today() - timedelta(days=30)},
            actor=self.admin,
        )

    def _make_employee(self, first, last, company, dep, pos, lifecycle_status="active"):
        u = User.objects.create_user(
            username=f"{first.lower()}_{last.lower()}_{Employee.objects.count()}",
            password="pass12345",
        )
        e = Employee.objects.create(
            employee_user_id=u,
            employee_first_name=first,
            employee_last_name=last,
            email=f"{first.lower()}{Employee.objects.count()}@example.com",
            is_active=True,
        )
        wi = getattr(e, "employee_work_info", None)
        if wi is None:
            EmployeeWorkInformation.objects.create(
                employee_id=e,
                company_id=company,
                department_id=dep,
                job_position_id=pos,
                date_joining=date.today() - timedelta(days=365),
            )
        else:
            wi.company_id = company
            wi.department_id = dep
            wi.job_position_id = pos
            wi.date_joining = date.today() - timedelta(days=365)
            wi.save()
        e.refresh_from_db()
        if lifecycle_status:
            EmployeeLifecycleStatus.objects.create(
                employee=e,
                status=lifecycle_status,
                effective_from=date.today() - timedelta(days=30),
            )
        return e

    def _movement(self, **kwargs):
        data = {
            "employee": self.emp,
            "movement_type": "promotion",
            "effective_date": date.today(),
            "reason": "Promotion",
            "to_job_position": self.pos2,
            "to_job_title": self.title2,
            "to_job_level": self.level2,
            "to_grade": self.grade2,
        }
        data.update(kwargs)
        return create_movement(actor=self.admin, **data)

    def _submit_and_approve(self, movement):
        submit_movement(movement, actor=self.admin)
        approve_movement(movement, actor=self.actor)
        movement.refresh_from_db()
        return movement

    def _make_transfer_nodes(self, **overrides):
        """Create a coherent department/section/group/title/position set."""
        dep = overrides.get("department") or Department.objects.create(
            department="Engineering"
        )
        if not dep.company_id.filter(id=self.company.id).exists():
            dep.company_id.add(self.company)
        pos = overrides.get("position") or JobPosition.objects.create(
            department_id=dep, job_position="Platform"
        )
        pos.company_id.add(self.company)
        section = overrides.get("section") or save_section(
            Section(name="Platform", department_id=dep),
            company_ids=[self.company.id],
        )
        group = overrides.get("group") or save_group(
            Group(name="Core", section_id=section),
            company_ids=[self.company.id],
        )
        title = overrides.get("title") or save_job_title(
            JobTitle(name="Architect", group_id=group),
            company_ids=[self.company.id],
        )
        return {
            "department": dep,
            "position": pos,
            "section": section,
            "group": group,
            "title": title,
        }


class MovementBase(MovementScenario, TestCase):
    pass


class MovementServiceTests(MovementBase):
    def test_create_and_snapshot(self):
        m = self._movement()
        self.assertEqual(m.status, "draft")
        self.assertEqual(m.from_department_id, self.dep.id)
        self.assertEqual(m.from_job_position_id, self.pos.id)
        self.assertEqual(m.from_job_title_id, self.title.id)
        self.assertEqual(m.from_section_id, self.section.id)
        self.assertEqual(m.from_group_id, self.group.id)
        self.assertEqual(m.from_job_level_id, self.level.id)
        self.assertEqual(m.from_grade_id, self.grade.id)
        self.assertEqual(m.from_reporting_manager_id, self.manager.id)

    def test_submit_approve_applies_today(self):
        m = self._movement()
        submit_movement(m, actor=self.admin)
        m.refresh_from_db()
        self.assertEqual(m.status, "pending_approval")
        approval = m.approvals.get()
        self.assertEqual(approval.status, "pending")
        approve_movement(m, actor=self.actor, comment="ok")
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_APPLIED)
        self.assertIsNotNone(m.applied_org_assignment_id)
        self.assertEqual(m.applied_org_assignment.effective_from, m.effective_date)
        self.assertIn(f"#{m.pk}", m.applied_org_assignment.note)
        self.assertEqual(m.approvals.get().status, "approved")
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.employee_work_info.job_position_id_id, self.pos2.id)

    def test_promotion_applies_job_level_and_grade(self):
        m = self._movement(
            movement_type="promotion",
            to_job_position=None,
            to_job_title=None,
        )
        self._submit_and_approve(m)
        self.assertEqual(m.status, STATUS_APPLIED)
        assignment = m.applied_org_assignment
        self.assertIsNotNone(assignment)
        self.assertEqual(assignment.job_level_id, self.level2.id)
        self.assertEqual(assignment.grade_id, self.grade2.id)

    def test_demotion_applies_lower_level_and_grade(self):
        level0 = JobLevel.objects.create(name="L0")
        level0.company_id.add(self.company)
        grade0 = Grade.objects.create(name="G0")
        grade0.company_id.add(self.company)
        m = self._movement(
            movement_type="demotion",
            to_job_position=None,
            to_job_title=None,
            to_job_level=level0,
            to_grade=grade0,
        )
        self._submit_and_approve(m)
        self.assertEqual(m.status, STATUS_APPLIED)
        self.assertEqual(m.applied_org_assignment.job_level_id, level0.id)
        self.assertEqual(m.applied_org_assignment.grade_id, grade0.id)

    def test_job_title_position_change(self):
        m = self._movement(
            movement_type="job_title_position_change",
            to_job_level=None,
            to_grade=None,
        )
        self._submit_and_approve(m)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.employee_work_info.job_position_id_id, self.pos2.id)
        self.assertEqual(m.applied_org_assignment.job_title_id, self.title2.id)

    def test_job_level_change(self):
        m = self._movement(
            movement_type="job_level_change",
            to_job_position=None,
            to_job_title=None,
            to_grade=None,
        )
        self._submit_and_approve(m)
        self.assertEqual(m.applied_org_assignment.job_level_id, self.level2.id)

    def test_grade_change(self):
        m = self._movement(
            movement_type="grade_change",
            to_job_position=None,
            to_job_title=None,
            to_job_level=None,
        )
        self._submit_and_approve(m)
        self.assertEqual(m.applied_org_assignment.grade_id, self.grade2.id)

    def test_section_group_transfer(self):
        nodes = self._make_transfer_nodes()
        m = self._movement(
            movement_type="section_group_transfer",
            to_department=None,
            to_section=nodes["section"],
            to_group=nodes["group"],
            to_job_title=nodes["title"],
            to_job_position=nodes["position"],
            to_job_level=None,
            to_grade=None,
        )
        self._submit_and_approve(m)
        self.assertEqual(m.status, STATUS_APPLIED)
        assignment = m.applied_org_assignment
        self.assertEqual(assignment.section_id, nodes["section"].id)
        self.assertEqual(assignment.group_id, nodes["group"].id)
        self.assertEqual(assignment.job_title_id, nodes["title"].id)

    def test_reporting_manager_change(self):
        m = self._movement(
            movement_type="reporting_manager_change",
            to_reporting_manager=self.reviewer,
            to_job_position=None,
            to_job_title=None,
            to_job_level=None,
            to_grade=None,
        )
        self._submit_and_approve(m)
        self.assertEqual(m.status, STATUS_APPLIED)
        self.assertIsNotNone(m.applied_reporting_assignment_id)
        self.assertEqual(m.applied_reporting_assignment.manager_id, self.reviewer.id)
        self.emp.refresh_from_db()
        self.assertEqual(
            self.emp.employee_work_info.reporting_manager_id_id, self.reviewer.id
        )

    def test_combined_movement(self):
        nodes = self._make_transfer_nodes()
        m = self._movement(
            movement_type="combined",
            to_department=nodes["department"],
            to_section=nodes["section"],
            to_group=nodes["group"],
            to_job_title=nodes["title"],
            to_job_position=nodes["position"],
            to_job_level=self.level2,
            to_grade=self.grade2,
            to_reporting_manager=self.reviewer,
        )
        self._submit_and_approve(m)
        self.assertEqual(m.status, STATUS_APPLIED)
        self.emp.refresh_from_db()
        self.assertEqual(
            self.emp.employee_work_info.department_id_id, nodes["department"].id
        )
        self.assertEqual(
            self.emp.employee_work_info.job_position_id_id, nodes["position"].id
        )
        assignment = m.applied_org_assignment
        self.assertEqual(assignment.section_id, nodes["section"].id)
        self.assertEqual(assignment.group_id, nodes["group"].id)
        self.assertEqual(assignment.job_title_id, nodes["title"].id)
        self.assertEqual(assignment.job_level_id, self.level2.id)
        self.assertEqual(assignment.grade_id, self.grade2.id)
        self.assertIsNotNone(m.applied_reporting_assignment_id)

    def test_department_transfer(self):
        dep2 = Department.objects.create(department="Ops")
        dep2.company_id.add(self.company)
        m = self._movement(
            movement_type="department_transfer",
            to_department=dep2,
            to_job_position=None,
            to_job_title=None,
            to_job_level=None,
            to_grade=None,
        )
        self._submit_and_approve(m)
        self.emp.employee_work_info.refresh_from_db()
        self.assertEqual(self.emp.employee_work_info.department_id_id, dep2.id)

    def test_reject_flow(self):
        m = self._movement()
        submit_movement(m, actor=self.admin)
        reject_movement(m, actor=self.actor, comment="no")
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_REJECTED)
        self.assertIsNotNone(m.rejected_at)
        self.assertIsNone(m.applied_org_assignment_id)
        self.assertEqual(m.approvals.get().status, "rejected")

    def test_cancel_draft(self):
        m = self._movement()
        cancel_movement(m, actor=self.admin)
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_CANCELLED)

    def test_cancel_pending_activation(self):
        m = self._movement(effective_date=date.today() + timedelta(days=2))
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        cancel_movement(m, actor=self.admin)
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_CANCELLED)

    def test_cannot_cancel_applied(self):
        m = self._submit_and_approve(self._movement())
        with self.assertRaises(ValidationError):
            cancel_movement(m, actor=self.admin)

    def test_invalid_transition_reject_after_applied(self):
        m = self._movement()
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        with self.assertRaises(ValidationError):
            reject_movement(m, actor=self.actor)

    def test_double_submit_rejected(self):
        m = self._movement()
        submit_movement(m, actor=self.admin)
        with self.assertRaises(ValidationError):
            submit_movement(m, actor=self.admin)

    def test_approve_draft_rejected(self):
        m = self._movement()
        with self.assertRaises(ValidationError):
            approve_movement(m, actor=self.actor)

    def test_requester_cannot_self_approve(self):
        m = create_movement(
            actor=self.actor,
            employee=self.emp,
            movement_type="grade_change",
            effective_date=date.today(),
            to_grade=self.grade2,
        )
        submit_movement(m, actor=self.actor)
        with self.assertRaises(ValidationError):
            approve_movement(m, actor=self.actor)

    def test_future_effective_pending_activation_then_apply_due(self):
        m = self._movement(effective_date=date.today() + timedelta(days=5))
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_PENDING_ACTIVATION)
        self.assertIsNone(m.applied_org_assignment_id)
        # current assignment must not change before the effective date
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.employee_work_info.job_position_id_id, self.pos.id)
        # not due yet
        result = apply_due_movements(actor=self.admin)
        self.assertEqual(result["applied"], [])
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_PENDING_ACTIVATION)

        # simulate due date arrival (command would run on/after effective date)
        EmployeeMovement.objects.filter(pk=m.pk).update(effective_date=date.today())
        result = apply_due_movements(actor=self.admin)
        self.assertIn(m.id, result["applied"])
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_APPLIED)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.employee_work_info.job_position_id_id, self.pos2.id)

    def test_cancelled_future_not_applied_when_due(self):
        m = self._movement(effective_date=date.today() + timedelta(days=2))
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        cancel_movement(m, actor=self.admin)
        EmployeeMovement.objects.filter(pk=m.pk).update(effective_date=date.today())
        result = apply_due_movements(actor=self.admin)
        self.assertNotIn(m.id, result["applied"])
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_CANCELLED)

    def test_idempotent_apply(self):
        m = self._movement()
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        m.refresh_from_db()
        first = m.applied_org_assignment_id
        applied = apply_movement(m, actor=self.admin)
        self.assertEqual(applied.status, STATUS_APPLIED)
        self.assertEqual(applied.applied_org_assignment_id, first)
        self.assertEqual(
            EmployeeOrgAssignment.objects.filter(
                employee=self.emp, note=f"Applied from movement #{m.pk}"
            ).count(),
            1,
        )
        # repeated due runs remain idempotent
        result = apply_due_movements(actor=self.admin)
        self.assertNotIn(m.id, result["applied"])
        self.assertEqual(
            EmployeeOrgAssignment.objects.filter(
                employee=self.emp, note=f"Applied from movement #{m.pk}"
            ).count(),
            1,
        )

    def test_failed_activation_rolls_back_and_retries(self):
        m = self._movement(
            effective_date=date.today() + timedelta(days=3),
            to_reporting_manager=self.reviewer,
        )
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        EmployeeMovement.objects.filter(pk=m.pk).update(effective_date=date.today())

        original_position = self.emp.employee_work_info.job_position_id_id
        org_count = EmployeeOrgAssignment.objects.filter(employee=self.emp).count()
        reporting_count = EmployeeReportingAssignment.objects.filter(
            employee=self.emp
        ).count()

        with patch(
            "hris_movement.services.save_reporting_assignment",
            side_effect=ValidationError("reporting write failed"),
        ):
            result = apply_due_movements(actor=self.admin)

        self.assertIn(m.id, [item["id"] for item in result["failed"]])
        m.refresh_from_db()
        self.assertEqual(m.status, "failed")
        self.assertIn("reporting write failed", m.failure_reason)
        self.emp.refresh_from_db()
        self.assertEqual(
            self.emp.employee_work_info.job_position_id_id, original_position
        )
        self.assertEqual(
            EmployeeOrgAssignment.objects.filter(employee=self.emp).count(), org_count
        )
        self.assertEqual(
            EmployeeReportingAssignment.objects.filter(
                employee=self.emp
            ).count(),
            reporting_count,
        )

        # fix the transient failure and retry: activation completes once
        applied = apply_movement(m, actor=self.admin)
        self.assertEqual(applied.status, STATUS_APPLIED)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.employee_work_info.job_position_id_id, self.pos2.id)
        self.assertEqual(
            EmployeeOrgAssignment.objects.filter(
                employee=self.emp, note=f"Applied from movement #{m.pk}"
            ).count(),
            1,
        )

    def test_reporting_self_reference_rejected(self):
        with self.assertRaises(ValidationError):
            self._movement(
                movement_type="reporting_manager_change",
                to_reporting_manager=self.emp,
                to_job_position=None,
                to_job_title=None,
                to_job_level=None,
                to_grade=None,
            )

    def test_reporting_cycle_rejected(self):
        from hris_employee.services import validate_reporting_assignment

        with self.assertRaises(ValidationError):
            validate_reporting_assignment(
                self.manager, self.emp, effective_from=date.today()
            )
        e3 = self._make_employee("Cara", "C", self.company, self.dep, self.pos)
        save_reporting_assignment(
            e3,
            self.emp,
            {"effective_from": date.today() - timedelta(days=10)},
            actor=self.admin,
        )
        m = self._movement(
            movement_type="reporting_manager_change",
            to_reporting_manager=e3,
            to_job_position=None,
            to_job_title=None,
            to_job_level=None,
            to_grade=None,
        )
        submit_movement(m, actor=self.admin)
        with self.assertRaises(ValidationError):
            approve_movement(m, actor=self.actor)
        m.refresh_from_db()
        self.assertNotEqual(m.status, STATUS_APPLIED)

    def test_cross_company_reporting_rejected(self):
        with self.assertRaises(ValidationError):
            self._movement(
                movement_type="reporting_manager_change",
                to_reporting_manager=self.other,
                to_job_position=None,
                to_job_title=None,
                to_job_level=None,
                to_grade=None,
            )

    def test_cross_company_department_rejected(self):
        with self.assertRaises(ValidationError):
            self._movement(
                movement_type="department_transfer",
                to_department=self.dep_b,
                to_job_position=None,
                to_job_title=None,
                to_job_level=None,
                to_grade=None,
            )

    def test_inactive_target_rejected(self):
        self.title2.is_active = False
        self.title2.save(update_fields=["is_active"])
        with self.assertRaises(ValidationError):
            self._movement()

    def test_inactive_reporting_manager_rejected(self):
        self.reviewer.is_active = False
        self.reviewer.save(update_fields=["is_active"])
        with self.assertRaises(ValidationError):
            self._movement(
                movement_type="reporting_manager_change",
                to_reporting_manager=self.reviewer,
                to_job_position=None,
                to_job_title=None,
                to_job_level=None,
                to_grade=None,
            )

    def test_invalid_hierarchy_section_department(self):
        dep2 = Department.objects.create(department="Ops")
        dep2.company_id.add(self.company)
        section2 = save_section(
            Section(name="Ops Section", department_id=dep2),
            company_ids=[self.company.id],
        )
        with self.assertRaises(ValidationError):
            self._movement(to_department=self.dep, to_section=section2)

    def test_invalid_hierarchy_group_section(self):
        other_section = save_section(
            Section(name="Other", department_id=self.dep),
            company_ids=[self.company.id],
        )
        other_group = save_group(
            Group(name="Other Group", section_id=other_section),
            company_ids=[self.company.id],
        )
        with self.assertRaises(ValidationError):
            self._movement(to_section=self.section, to_group=other_group)

    def test_invalid_hierarchy_job_title_group(self):
        group2 = save_group(
            Group(name="Frontend", section_id=self.section),
            company_ids=[self.company.id],
        )
        with self.assertRaises(ValidationError):
            self._movement(to_group=group2, to_job_title=self.title)

    def test_conflicting_open_request_same_effective_date(self):
        emp = self._make_employee("C1", "C1", self.company, self.dep, self.pos)
        self._movement(
            employee=emp, effective_date=date.today() + timedelta(days=10)
        )
        with self.assertRaises(ValidationError) as ctx:
            self._movement(
                employee=emp, effective_date=date.today() + timedelta(days=10)
            )
        self.assertIn("Only one employee movement is allowed per effective date", str(ctx.exception))

    def test_same_date_different_movement_type_blocked(self):
        emp = self._make_employee("C1b", "C1b", self.company, self.dep, self.pos)
        self._movement(
            employee=emp,
            movement_type="promotion",
            effective_date=date.today() + timedelta(days=11),
            to_job_position=self.pos2,
            to_job_title=self.title2,
        )
        with self.assertRaises(ValidationError):
            self._movement(
                employee=emp,
                movement_type="grade_change",
                effective_date=date.today() + timedelta(days=11),
                to_grade=self.grade2,
            )

    def test_rejected_request_does_not_block_replacement_same_date(self):
        emp = self._make_employee("C2", "C2", self.company, self.dep, self.pos)
        m = self._movement(employee=emp, effective_date=date.today() + timedelta(days=12), to_grade=self.grade2)
        submit_movement(m, actor=self.admin)
        reject_movement(m, actor=self.actor, comment="no")
        m2 = self._movement(employee=emp, effective_date=date.today() + timedelta(days=12), to_grade=self.grade2)
        self.assertIsNotNone(m2.pk)

    def test_cancelled_request_does_not_block_replacement_same_date(self):
        emp = self._make_employee("C3", "C3", self.company, self.dep, self.pos)
        m = self._movement(employee=emp, effective_date=date.today() + timedelta(days=13), to_grade=self.grade2)
        cancel_movement(m, actor=self.admin)
        m2 = self._movement(employee=emp, effective_date=date.today() + timedelta(days=13), to_grade=self.grade2)
        self.assertIsNotNone(m2.pk)

    def test_applied_movement_blocks_another_same_date(self):
        emp = self._make_employee("C4", "C4", self.company, self.dep, self.pos)
        save_org_assignment(emp, {"effective_from": date.today() - timedelta(days=10), "section": self.section, "group": self.group, "job_title": self.title, "job_level": self.level, "grade": self.grade}, actor=self.admin)
        m = self._movement(employee=emp, effective_date=date.today(), to_grade=self.grade2)
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_APPLIED)
        with self.assertRaises(ValidationError):
            self._movement(employee=emp, effective_date=date.today(), to_job_level=self.level2)

    def test_pending_future_approved_blocks_conflicting_same_date(self):
        emp = self._make_employee("C5", "C5", self.company, self.dep, self.pos)
        m = self._movement(employee=emp, effective_date=date.today() + timedelta(days=20), to_grade=self.grade2)
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_PENDING_ACTIVATION)
        with self.assertRaises(ValidationError):
            self._movement(employee=emp, effective_date=date.today() + timedelta(days=20), to_job_level=self.level2)

    def test_failed_movement_blocks_replacement_but_can_be_cancelled(self):
        emp = self._make_employee("C6", "C6", self.company, self.dep, self.pos)
        m = self._movement(employee=emp, effective_date=date.today() + timedelta(days=21), to_grade=self.grade2)
        EmployeeMovement.objects.filter(pk=m.pk).update(status="failed", failure_reason="boom")
        m.refresh_from_db()
        with self.assertRaises(ValidationError) as ctx:
            self._movement(employee=emp, effective_date=date.today() + timedelta(days=21), to_job_level=self.level2)
        self.assertIn("retry or cancel", str(ctx.exception))
        cancel_movement(m, actor=self.admin)
        m2 = self._movement(employee=emp, effective_date=date.today() + timedelta(days=21), to_job_level=self.level2)
        self.assertIsNotNone(m2.pk)

    def test_different_employees_same_date_allowed(self):
        e1 = self._make_employee("D1", "D1", self.company, self.dep, self.pos)
        e2 = self._make_employee("D2", "D2", self.company, self.dep, self.pos)
        m1 = self._movement(employee=e1, effective_date=date.today() + timedelta(days=22), to_grade=self.grade2)
        m2 = self._movement(employee=e2, effective_date=date.today() + timedelta(days=22), to_grade=self.grade2)
        self.assertNotEqual(m1.pk, m2.pk)

    def test_same_employee_different_dates_allowed(self):
        emp = self._make_employee("D3", "D3", self.company, self.dep, self.pos)
        m1 = self._movement(employee=emp, effective_date=date.today() + timedelta(days=23), to_grade=self.grade2)
        m2 = self._movement(employee=emp, effective_date=date.today() + timedelta(days=24), to_job_level=self.level2)
        self.assertNotEqual(m1.pk, m2.pk)

    # --- Decision B: lifecycle eligibility ---
    def _set_lifecycle(self, employee, status, effective_from):
        EmployeeLifecycleStatus.objects.filter(employee=employee, effective_to__isnull=True).update(effective_to=effective_from - timedelta(days=1))
        return EmployeeLifecycleStatus.objects.create(employee=employee, status=status, effective_from=effective_from)

    def test_lifecycle_draft_employee_blocked(self):
        emp = self._make_employee("LD", "LD", self.company, self.dep, self.pos, lifecycle_status="draft")
        with self.assertRaises(ValidationError) as ctx:
            self._movement(employee=emp, to_grade=self.grade2)
        self.assertIn("lifecycle status", str(ctx.exception).lower())

    def test_lifecycle_probation_allowed(self):
        emp = self._make_employee("LP", "LP", self.company, self.dep, self.pos, lifecycle_status="probation")
        m = self._movement(employee=emp, to_grade=self.grade2)
        self.assertIsNotNone(m.pk)

    def test_lifecycle_active_allowed(self):
        emp = self._make_employee("LA", "LA", self.company, self.dep, self.pos, lifecycle_status="active")
        m = self._movement(employee=emp, to_grade=self.grade2)
        self.assertIsNotNone(m.pk)

    def test_lifecycle_on_leave_allowed(self):
        emp = self._make_employee("LL", "LL", self.company, self.dep, self.pos, lifecycle_status="on_leave")
        m = self._movement(employee=emp, to_grade=self.grade2)
        self.assertIsNotNone(m.pk)

    def test_lifecycle_resigned_blocked(self):
        emp = self._make_employee("LR", "LR", self.company, self.dep, self.pos, lifecycle_status="resigned")
        with self.assertRaises(ValidationError):
            self._movement(employee=emp, to_grade=self.grade2)

    def test_lifecycle_terminated_blocked(self):
        emp = self._make_employee("LT", "LT", self.company, self.dep, self.pos, lifecycle_status="terminated")
        with self.assertRaises(ValidationError):
            self._movement(employee=emp, to_grade=self.grade2)

    def test_missing_lifecycle_status_fails_safely(self):
        emp = self._make_employee("LM", "LM", self.company, self.dep, self.pos, lifecycle_status=None)
        with self.assertRaises(ValidationError) as ctx:
            self._movement(employee=emp, to_grade=self.grade2)
        self.assertIn("missing", str(ctx.exception).lower())

    def test_lifecycle_change_between_creation_and_submission_revalidated(self):
        emp = self._make_employee("LS", "LS", self.company, self.dep, self.pos, lifecycle_status="active")
        m = self._movement(employee=emp, effective_date=date.today() + timedelta(days=5), to_grade=self.grade2)
        # lifecycle becomes resigned before effective date
        self._set_lifecycle(emp, "resigned", date.today() - timedelta(days=1))
        with self.assertRaises(ValidationError):
            submit_movement(m, actor=self.admin)

    def test_lifecycle_change_between_submission_and_approval_revalidated(self):
        emp = self._make_employee("LA2", "LA2", self.company, self.dep, self.pos, lifecycle_status="active")
        m = self._movement(employee=emp, effective_date=date.today() + timedelta(days=6), to_grade=self.grade2)
        submit_movement(m, actor=self.admin)
        self._set_lifecycle(emp, "terminated", date.today() - timedelta(days=1))
        with self.assertRaises(ValidationError):
            approve_movement(m, actor=self.actor)

    def test_lifecycle_change_after_approval_before_future_activation_revalidated(self):
        emp = self._make_employee("LF", "LF", self.company, self.dep, self.pos, lifecycle_status="active")
        save_org_assignment(emp, {"effective_from": date.today() - timedelta(days=10), "section": self.section, "group": self.group, "job_title": self.title, "job_level": self.level, "grade": self.grade}, actor=self.admin)
        m = self._movement(employee=emp, effective_date=date.today() + timedelta(days=7), to_grade=self.grade2)
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_PENDING_ACTIVATION)
        # becomes resigned before activation
        self._set_lifecycle(emp, "resigned", date.today() - timedelta(days=1))
        EmployeeMovement.objects.filter(pk=m.pk).update(effective_date=date.today())
        res = apply_due_movements(actor=self.admin)
        m.refresh_from_db()
        emp.refresh_from_db()
        self.assertEqual(m.status, "failed")
        self.assertIn("lifecycle", (m.failure_reason or "").lower())
        self.assertIsNone(m.applied_org_assignment_id)
        # no partial history row
        self.assertEqual(EmployeeOrgAssignment.objects.filter(employee=emp, note=f"Applied from movement #{m.pk}").count(), 0)

    def test_existing_eligible_same_day_movement_still_applies(self):
        emp = self._make_employee("LE", "LE", self.company, self.dep, self.pos, lifecycle_status="active")
        save_org_assignment(emp, {"effective_from": date.today() - timedelta(days=10), "section": self.section, "group": self.group, "job_title": self.title, "job_level": self.level, "grade": self.grade}, actor=self.admin)
        m = self._movement(employee=emp, effective_date=date.today(), to_grade=self.grade2)
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_APPLIED)

    def test_approval_requires_permission(self):
        no_approve = User.objects.create_user(
            username="noapprove", password="pass12345"
        )
        m = self._movement()
        submit_movement(m, actor=self.admin)
        with self.assertRaises(ValidationError):
            approve_movement(m, actor=no_approve)

    def test_create_requires_permission(self):
        nobody = User.objects.create_user(username="nobody", password="pass12345")
        with self.assertRaises(ValidationError):
            create_movement(
                actor=nobody,
                employee=self.emp,
                movement_type="grade_change",
                effective_date=date.today() + timedelta(days=1),
                to_grade=self.grade2,
            )


class MovementApiTests(MovementBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def test_create_submit_approve_api(self):
        res = self.client.post(
            "/api/v1/employee-movement/movements/",
            {
                "employee": self.emp.id,
                "movement_type": "promotion",
                "effective_date": str(date.today()),
                "reason": "api",
                "to_job_position": self.pos2.id,
                "to_job_title": self.title2.id,
                "to_job_level": self.level2.id,
                "to_grade": self.grade2.id,
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.assertIn("from_job_title", res.data)
        self.assertEqual(res.data["status"], "draft")
        mid = res.data["id"]
        res = self.client.post(
            f"/api/v1/employee-movement/movements/{mid}/submit/", {}, format="json"
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["status"], "pending_approval")
        res = self.client.post(
            f"/api/v1/employee-movement/movements/{mid}/approve/",
            {"comment": "ok"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["status"], STATUS_APPLIED)
        self.assertIsNotNone(res.data["applied_org_assignment"])

    def test_future_approval_via_api_stays_pending_until_due(self):
        res = self.client.post(
            "/api/v1/employee-movement/movements/",
            {
                "employee": self.emp.id,
                "movement_type": "grade_change",
                "effective_date": str(date.today() + timedelta(days=4)),
                "to_grade": self.grade2.id,
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        mid = res.data["id"]
        self.client.post(
            f"/api/v1/employee-movement/movements/{mid}/submit/", {}, format="json"
        )
        res = self.client.post(
            f"/api/v1/employee-movement/movements/{mid}/approve/", {}, format="json"
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["status"], STATUS_PENDING_ACTIVATION)
        self.assertIsNone(res.data["applied_org_assignment"])

        EmployeeMovement.objects.filter(pk=mid).update(effective_date=date.today())
        res = self.client.post(
            "/api/v1/employee-movement/movements/apply-due/", {}, format="json"
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertIn(mid, res.data["applied"])

    def test_reject_via_api(self):
        m = self._movement()
        submit_movement(m, actor=self.admin)
        res = self.client.post(
            f"/api/v1/employee-movement/movements/{m.id}/reject/",
            {"comment": "not now"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["status"], STATUS_REJECTED)

    def test_invalid_transition_returns_400(self):
        m = self._movement()
        res = self.client.post(
            f"/api/v1/employee-movement/movements/{m.id}/approve/", {}, format="json"
        )
        self.assertEqual(res.status_code, 400, res.content)

    def test_unauthorized_user_cannot_approve(self):
        m = self._movement()
        submit_movement(m, actor=self.admin)
        u = User.objects.create_user(username="plain", password="pass12345")
        c = APIClient()
        c.force_authenticate(u)
        res = c.post(
            f"/api/v1/employee-movement/movements/{m.id}/approve/", {}, format="json"
        )
        self.assertIn(res.status_code, [403, 404])

    def test_unauthorized_user_cannot_create(self):
        u = User.objects.create_user(username="plain_create", password="pass12345")
        c = APIClient()
        c.force_authenticate(u)
        res = c.post(
            "/api/v1/employee-movement/movements/",
            {
                "employee": self.emp.id,
                "movement_type": "grade_change",
                "effective_date": str(date.today()),
                "to_grade": self.grade2.id,
            },
            format="json",
        )
        self.assertEqual(res.status_code, 403, res.content)

    def test_scope_filters_by_selected_company(self):
        from horilla.horilla_middlewares import set_selected_company
        from hris_movement.api_views import _scope

        m_b = create_movement(
            actor=self.admin,
            employee=self.other,
            movement_type="combined",
            effective_date=date.today() + timedelta(days=20),
            reason="other company",
        )
        m_a = self._movement(effective_date=date.today() + timedelta(days=21))
        try:
            set_selected_company(self.company.id)
            ids = list(_scope(self.admin).values_list("id", flat=True))
        finally:
            set_selected_company(None)
        self.assertIn(m_a.id, ids)
        self.assertNotIn(m_b.id, ids)


class MovementConcurrencyTests(MovementScenario, TransactionTestCase):
    def test_concurrent_apply_creates_single_assignment(self):
        m = self._movement(effective_date=date.today() + timedelta(days=2))
        submit_movement(m, actor=self.admin)
        approve_movement(m, actor=self.actor)
        EmployeeMovement.objects.filter(pk=m.pk).update(effective_date=date.today())

        barrier = threading.Barrier(2)
        errors = []

        def worker():
            try:
                barrier.wait(timeout=10)
                apply_movement(
                    EmployeeMovement.objects.get(pk=m.pk), actor=self.admin
                )
            except Exception as exc:  # pragma: no cover - diagnostics only
                errors.append(exc)
            finally:
                connections.close_all()

        threads = [threading.Thread(target=worker) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
        self.assertEqual(errors, [])
        self.assertEqual(
            EmployeeOrgAssignment.objects.filter(
                employee=self.emp, note=f"Applied from movement #{m.pk}"
            ).count(),
            1,
        )
        m.refresh_from_db()
        self.assertEqual(m.status, STATUS_APPLIED)
