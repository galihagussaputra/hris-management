"""First-party web routes for organization structure settings.

Registered by ``HrisOrganizationConfig.ready()`` so upstream URL files stay
untouched.
"""

from django.urls import path

from . import cbv, views

urlpatterns = [
    path(
        "settings/organization/sections/",
        views.section_settings,
        name="organization-section-view",
    ),
    path(
        "organization/section-list/",
        cbv.SectionListView.as_view(),
        name="organization-section-list",
    ),
    path(
        "organization/section-nav/",
        cbv.SectionNavView.as_view(),
        name="organization-section-nav",
    ),
    path(
        "organization/section-detail/<int:pk>/",
        cbv.SectionDetailView.as_view(),
        name="organization-section-detail",
    ),
    path(
        "organization/section-create/",
        cbv.SectionFormView.as_view(),
        name="organization-section-create",
    ),
    path(
        "organization/section-update/<int:pk>/",
        cbv.SectionFormView.as_view(),
        name="organization-section-update",
    ),
    path(
        "organization/section-archive/<int:pk>/",
        views.section_archive,
        name="organization-section-archive",
    ),
    path(
        "settings/organization/groups/",
        views.group_settings,
        name="organization-group-view",
    ),
    path(
        "organization/group-list/",
        cbv.GroupListView.as_view(),
        name="organization-group-list",
    ),
    path(
        "organization/group-nav/",
        cbv.GroupNavView.as_view(),
        name="organization-group-nav",
    ),
    path(
        "organization/group-detail/<int:pk>/",
        cbv.GroupDetailView.as_view(),
        name="organization-group-detail",
    ),
    path(
        "organization/group-create/",
        cbv.GroupFormView.as_view(),
        name="organization-group-create",
    ),
    path(
        "organization/group-update/<int:pk>/",
        cbv.GroupFormView.as_view(),
        name="organization-group-update",
    ),
    path(
        "organization/group-archive/<int:pk>/",
        views.group_archive,
        name="organization-group-archive",
    ),
]
