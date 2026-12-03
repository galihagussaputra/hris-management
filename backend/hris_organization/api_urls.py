"""URLs for the first-party organization structure API."""

from django.urls import path

from .api_views import GroupView, JobTitleView, SectionView

urlpatterns = [
    path("sections/", SectionView.as_view(), name="api-organization-section-list"),
    path(
        "sections/<int:pk>/",
        SectionView.as_view(),
        name="api-organization-section-detail",
    ),
    path("groups/", GroupView.as_view(), name="api-organization-group-list"),
    path(
        "groups/<int:pk>/",
        GroupView.as_view(),
        name="api-organization-group-detail",
    ),
    path(
        "job-titles/",
        JobTitleView.as_view(),
        name="api-organization-job-title-list",
    ),
    path(
        "job-titles/<int:pk>/",
        JobTitleView.as_view(),
        name="api-organization-job-title-detail",
    ),
]
