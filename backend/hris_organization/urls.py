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


urlpatterns += [
    path(
        "settings/organization/job-titles/",
        views.job_title_settings,
        name="organization-job-title-view",
    ),
    path(
        "organization/job-title-list/",
        cbv.JobTitleListView.as_view(),
        name="organization-job-title-list",
    ),
    path(
        "organization/job-title-nav/",
        cbv.JobTitleNavView.as_view(),
        name="organization-job-title-nav",
    ),
    path(
        "organization/job-title-detail/<int:pk>/",
        cbv.JobTitleDetailView.as_view(),
        name="organization-job-title-detail",
    ),
    path(
        "organization/job-title-create/",
        cbv.JobTitleFormView.as_view(),
        name="organization-job-title-create",
    ),
    path(
        "organization/job-title-update/<int:pk>/",
        cbv.JobTitleFormView.as_view(),
        name="organization-job-title-update",
    ),
    path(
        "organization/job-title-archive/<int:pk>/",
        views.job_title_archive,
        name="organization-job-title-archive",
    ),
]
