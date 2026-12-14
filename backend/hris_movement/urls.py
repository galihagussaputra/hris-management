from django.urls import path

from . import cbv

urlpatterns = [
    path("employee-movement/movements/", cbv.MovementListView.as_view(), name="hris-movement-view"),
    path("employee-movement/movements/nav/", cbv.MovementNavView.as_view(), name="hris-movement-nav"),
    path("employee-movement/movements/list/", cbv.MovementList.as_view(), name="hris-movement-list"),
    path("employee-movement/movements/create/", cbv.MovementFormView.as_view(), name="hris-movement-create"),
    path("employee-movement/movements/<int:pk>/edit/", cbv.MovementFormView.as_view(), name="hris-movement-edit"),
    path("employee-movement/movements/<int:pk>/submit/", cbv.movement_submit, name="hris-movement-submit"),
    path("employee-movement/movements/<int:pk>/approve/", cbv.movement_approve, name="hris-movement-approve"),
    path("employee-movement/movements/<int:pk>/reject/", cbv.movement_reject, name="hris-movement-reject"),
    path("employee-movement/movements/<int:pk>/cancel/", cbv.movement_cancel, name="hris-movement-cancel"),
    path("employee-movement/movements/<int:pk>/apply/", cbv.movement_apply, name="hris-movement-apply"),
]
