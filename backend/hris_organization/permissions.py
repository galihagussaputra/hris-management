"""Explicit permission policy for Phase 3A organization models.

Django auto-creates the standard view/add/change/delete permissions for each
model. Phase 3A intentionally does not grant them to any default group, user,
or fixture: access must be granted explicitly by an administrator.

Company-level scoping is enforced upstream by ``CompanyScopedBackend`` and
``HorillaCompanyManager``. This module only defines the public codenames and a
thin explicit ``user.has_perm`` wrapper for future web/API layers.
"""

from __future__ import annotations

ORG_PERMISSION_ACTIONS = ("view", "add", "change", "delete")

ORG_PERMISSION_MODELS = (
    "section",
    "group",
    "jobtitle",
    "joblevel",
    "grade",
    "positiontitlemapping",
)

ORG_PERMISSIONS = {
    model: tuple(f"{action}_{model}" for action in ORG_PERMISSION_ACTIONS)
    for model in ORG_PERMISSION_MODELS
}

ORG_FULL_PERMISSIONS = {
    model: tuple(f"hris_organization.{codename}" for codename in codenames)
    for model, codenames in ORG_PERMISSIONS.items()
}


def has_org_permission(user, model, action):
    """Return whether ``user`` explicitly holds an organization permission.

    ``user.has_perm`` remains the single source of truth so the company-scoped
    authentication backend is authoritative. This helper intentionally does
    not auto-grant or infer permissions from object state.
    """
    if model not in ORG_PERMISSIONS:
        raise ValueError(f"Unknown organization model: {model}")
    if action not in ORG_PERMISSION_ACTIONS:
        raise ValueError(f"Unknown organization permission action: {action}")
    if not getattr(user, "is_authenticated", False):
        return False
    return user.has_perm(f"hris_organization.{action}_{model}")
