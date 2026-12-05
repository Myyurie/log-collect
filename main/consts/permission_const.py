# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Permission constants: global roles, project-level roles, and project visibility criteria.

Kept in consts rather than admin_service: the semantics of `project_role_of` / `visible_project_ids`
are referenced simultaneously by web_api's auth dependencies, each service's read-path filtering,
and the frontend permission model, so there must be a single source of truth.

Three-layer semantics (this file is the authoritative definition):

- Global role `admin.role`: `super` can read and write all projects; `viewer` is read-only.
- Project-level `admin.project_roles`: JSON `{"<project_id>": "super"|"viewer"|"none"}`,
  **only applies to global viewers**.
- **A global super always has full read/write; per-project config has no effect on it** (see admin_service._resolve_role):
  a super admin already holds all platform-level permissions; allowing per-project demotion would create the
  self-contradictory state of "having platform permission but unable to see the project". Therefore a super admin's
  project_roles are inert data — kept in the DB, not read during evaluation; these configs take effect again
  if the account is later downgraded to viewer.
- Project-level evaluation for a global viewer: explicit config takes priority, **unconfigured projects are none** (fully invisible).

`none` means "no permission at all": neither writable nor visible — the project list, project dropdown, log records,
and homepage overview stats all exclude that project. This is intentional: being able to read logs means being able to read business data.
"""

# Global roles
ROLE_SUPER = "super"
ROLE_VIEWER = "viewer"
GLOBAL_ROLES = (ROLE_SUPER, ROLE_VIEWER)

# Project-level roles (one more than global: none)
PROJECT_ROLE_SUPER = "super"
PROJECT_ROLE_VIEWER = "viewer"
PROJECT_ROLE_NONE = "none"
PROJECT_ROLES = (PROJECT_ROLE_SUPER, PROJECT_ROLE_VIEWER, PROJECT_ROLE_NONE)

# Readable project-level roles (none is invisible)
READABLE_PROJECT_ROLES = (PROJECT_ROLE_SUPER, PROJECT_ROLE_VIEWER)

# Writable project-level roles
WRITABLE_PROJECT_ROLES = (PROJECT_ROLE_SUPER,)


def default_project_role(global_role: str | None) -> str:
    """The project-level role derived for a project when a global viewer hasn't explicitly configured it.

    Always none: a newly logged-in viewer shouldn't see all projects by default.

    A global super does not go through this function — admin_service._resolve_role short-circuits
    super to super directly and never reads per-project config.
    """
    return PROJECT_ROLE_NONE
