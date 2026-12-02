"""Admin registrations for organization structure."""

from django.contrib import admin

from .models import (
    Grade,
    GradeCompany,
    Group,
    GroupCompany,
    JobLevel,
    JobLevelCompany,
    JobTitle,
    JobTitleCompany,
    PositionTitleMapping,
    Section,
    SectionCompany,
)


class SectionCompanyInline(admin.TabularInline):
    model = SectionCompany
    extra = 1


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "department_id", "is_active")
    list_filter = ("is_active", "department_id")
    search_fields = ("name", "code")
    inlines = [SectionCompanyInline]
    exclude = ("company_id",)


class GroupCompanyInline(admin.TabularInline):
    model = GroupCompany
    extra = 1


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "section_id", "is_active")
    list_filter = ("is_active", "section_id")
    search_fields = ("name", "code")
    inlines = [GroupCompanyInline]
    exclude = ("company_id",)


class JobTitleCompanyInline(admin.TabularInline):
    model = JobTitleCompany
    extra = 1


@admin.register(JobTitle)
class JobTitleAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "group_id", "is_active")
    list_filter = ("is_active", "group_id")
    search_fields = ("name", "code")
    inlines = [JobTitleCompanyInline]
    exclude = ("company_id",)


class JobLevelCompanyInline(admin.TabularInline):
    model = JobLevelCompany
    extra = 1


@admin.register(JobLevel)
class JobLevelAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")
    inlines = [JobLevelCompanyInline]
    exclude = ("company_id",)


class GradeCompanyInline(admin.TabularInline):
    model = GradeCompany
    extra = 1


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")
    inlines = [GradeCompanyInline]
    exclude = ("company_id",)


@admin.register(PositionTitleMapping)
class PositionTitleMappingAdmin(admin.ModelAdmin):
    list_display = ("job_position", "job_title", "mapped_at", "mapped_by")
    list_filter = ("job_title",)
    search_fields = ("job_position__job_position", "job_title__name")
    readonly_fields = ("mapped_at", "mapped_by")
