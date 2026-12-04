"""URLs for the first-party organization structure API."""

from django.urls import path

from .api_views import (
    GradeView,
    GroupView,
    JobLevelView,
    JobTitleView,
    PositionTitleMappingView,
    SectionView,
)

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
    path(
        "job-levels/",
        JobLevelView.as_view(),
        name="api-organization-job-level-list",
    ),
    path(
        "job-levels/<int:pk>/",
        JobLevelView.as_view(),
        name="api-organization-job-level-detail",
    ),
    path("grades/", GradeView.as_view(), name="api-organization-grade-list"),
    path(
        "grades/<int:pk>/",
        GradeView.as_view(),
        name="api-organization-grade-detail",
    ),
    path(
        "position-title-mappings/",
        PositionTitleMappingView.as_view(),
        name="api-organization-position-title-mapping-list",
    ),
    path(
        "position-title-mappings/<int:pk>/",
        PositionTitleMappingView.as_view(),
        name="api-organization-position-title-mapping-detail",
    ),
]
