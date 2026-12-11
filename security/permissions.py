"""Explicit Role-Based Access Control (RBAC) for JPAIS Governance MVP."""
import json
from typing import Iterable

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "SYSTEM_ADMIN": [
        "view_dashboard",
        "manage_users",
        "manage_roles",
        "manage_divisions",
        "manage_processes",
        "manage_raci",
        "manage_authority",
        "manage_backups",
        "view_audit",
        "export_reports",
        # Explicitly NO approve_budget or clear_expenditure
    ],
    "EXECUTIVE_LEADERSHIP": [
        "view_dashboard",
        "manage_divisions",
        "manage_processes",
        "manage_raci",
        "manage_authority",
        "manage_programmes",
        "approve_budget",
        "clear_expenditure",
        "view_audit",
        "export_reports",
        "manage_risks",
    ],
    "FINANCE_REVIEWER": [
        "view_dashboard",
        "review_budget",
        "verify_expenditure",
        "manage_risks",
        "export_reports",
    ],
    "PROGRAMME_MANAGER": [
        "view_dashboard",
        "manage_programmes",
        "submit_budget",
        "enter_expenditure",
        "manage_risks",
        "export_reports",
    ],
    "DIVISION_USER": [
        "view_dashboard",
        "submit_budget",
        "enter_expenditure",
        "manage_risks",
    ],
    "LEGAL_COMPLIANCE_REVIEWER": [
        "view_dashboard",
        "review_budget",
        "manage_authority",
        "manage_risks",
        "export_reports",
    ],
    "INTERNAL_OVERSIGHT": [
        "view_dashboard",
        "view_audit",
        "manage_risks",
        "verify_expenditure",
        "export_reports",
    ],
    "READ_ONLY": [
        "view_dashboard",
    ],
}


class PermissionDeniedError(PermissionError):
    """Raised when a user lacks required RBAC permission."""


def get_permissions_for_role(role_code: str, custom_permissions_json: str | None = None) -> set[str]:
    perms = set(ROLE_PERMISSIONS.get(role_code, []))
    if custom_permissions_json:
        try:
            parsed = json.loads(custom_permissions_json)
            if isinstance(parsed, list):
                perms.update(str(p) for p in parsed)
        except json.JSONDecodeError:
            pass
    # Hard safety invariant: SYSTEM_ADMIN never automatically gets financial approval authority
    if role_code == "SYSTEM_ADMIN" and "approve_budget" in perms and not custom_permissions_json:
        perms.discard("approve_budget")
    return perms


def has_permission(role_code: str, permission: str) -> bool:
    return permission in get_permissions_for_role(role_code)


def require_permission(role_code: str, permission: str) -> None:
    if not has_permission(role_code, permission):
        raise PermissionDeniedError(
            f"Access denied: role '{role_code}' does not hold permission '{permission}'."
        )


def require_any_permission(role_code: str, permissions: Iterable[str]) -> None:
    allowed = get_permissions_for_role(role_code)
    if not any(p in allowed for p in permissions):
        raise PermissionDeniedError(
            f"Access denied: role '{role_code}' requires one of {list(permissions)}."
        )
