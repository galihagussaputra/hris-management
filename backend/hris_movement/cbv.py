from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.views import View

from horilla_views.generic.cbv.views import HorillaListView, HorillaNavView

from .filters import EmployeeMovementFilter
from .forms import EmployeeMovementForm
from .models import EmployeeMovement
from .permissions import can_approve, can_manage, can_view
from .services import (
    apply_movement,
    approve_movement,
    cancel_movement,
    reject_movement,
    submit_movement,
)


@method_decorator(login_required, name="dispatch")
class MovementListView(View):
    def get(self, request):
        if not can_view(request.user):
            raise PermissionDenied
        return render(request, "hris_movement/movement.html")


@method_decorator(login_required, name="dispatch")
class MovementNavView(HorillaNavView):
    nav_title = _("Employee Movements")
    search_url = reverse_lazy("hris-movement-list")
    search_swap_target = "#movementList"
    filter_instance = EmployeeMovementFilter()
    create_attrs = "data-toggle='oh-modal-toggle' data-target='#genericModal' hx-get='/employee-movement/movements/create/' hx-target='#genericModalBody'"


@method_decorator(login_required, name="dispatch")
class MovementList(HorillaListView):
    model = EmployeeMovement
    view_id = "movementList"
    filter_class = EmployeeMovementFilter
    search_url = reverse_lazy("hris-movement-list")
    action_method = "actions"
    columns = [
        (_("Employee"), "employee"),
        (_("Type"), "get_movement_type_display"),
        (_("Status"), "get_status_display"),
        (_("Effective Date"), "effective_date"),
        (_("Requested By"), "requested_by"),
        (_("Approved By"), "approved_by"),
        (_("Applied At"), "applied_at"),
    ]

    def dispatch(self, request, *args, **kwargs):
        if not can_view(request.user):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class MovementFormView(View):
    def get(self, request, pk=None):
        if not can_manage(request.user):
            raise PermissionDenied
        instance = get_object_or_404(EmployeeMovement, pk=pk) if pk else None
        form = EmployeeMovementForm(instance=instance)
        return render(request, "hris_movement/movement_form.html", {"form": form, "instance": instance})

    def post(self, request, pk=None):
        if not can_manage(request.user):
            raise PermissionDenied
        instance = get_object_or_404(EmployeeMovement, pk=pk) if pk else None
        form = EmployeeMovementForm(request.POST, instance=instance)
        if form.is_valid():
            obj = form.save(commit=False)
            try:
                if instance is None:
                    from .services import create_movement

                    create_movement(actor=request.user, **{f: getattr(obj, f) for f in form.fields.keys()})
                    messages.success(request, _("Movement created."))
                else:
                    from .services import update_draft_movement

                    update_draft_movement(instance, actor=request.user, **{f: getattr(obj, f) for f in form.fields.keys()})
                    messages.success(request, _("Movement updated."))
            except ValidationError as exc:
                if hasattr(exc, "message_dict"):
                    for field, errs in exc.message_dict.items():
                        if field in form.fields:
                            for e in errs:
                                form.add_error(field, e)
                        else:
                            form.add_error(None, errs[0] if isinstance(errs, list) else errs)
                else:
                    form.add_error(None, "; ".join(exc.messages))
                return render(request, "hris_movement/movement_form.html", {"form": form, "instance": instance})
            return HttpResponse("<script>window.location.reload()</script>")
        return render(request, "hris_movement/movement_form.html", {"form": form, "instance": instance})


def _action(request, pk, fn, perm_check):
    if not perm_check(request.user):
        raise PermissionDenied
    movement = get_object_or_404(EmployeeMovement, pk=pk)
    try:
        fn(movement, actor=request.user, comment=request.POST.get("comment", ""))
        messages.success(request, _("Movement updated."))
    except ValidationError as exc:
        messages.error(request, "; ".join(getattr(exc, "messages", [str(exc)])))
    return redirect("hris-movement-view")


@login_required
def movement_submit(request, pk):
    if request.method != "POST":
        return redirect("hris-movement-view")
    return _action(request, pk, submit_movement, can_manage)


@login_required
def movement_approve(request, pk):
    if request.method != "POST":
        return redirect("hris-movement-view")
    return _action(request, pk, approve_movement, can_approve)


@login_required
def movement_reject(request, pk):
    if request.method != "POST":
        return redirect("hris-movement-view")
    return _action(request, pk, reject_movement, can_approve)


@login_required
def movement_cancel(request, pk):
    if request.method != "POST":
        return redirect("hris-movement-view")
    return _action(request, pk, cancel_movement, can_manage)


def _apply_action(movement, actor, comment=""):
    return apply_movement(movement, actor=actor)


@login_required
def movement_apply(request, pk):
    if request.method != "POST":
        return redirect("hris-movement-view")
    return _action(request, pk, _apply_action, can_manage)
