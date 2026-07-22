from fastapi import Depends, HTTPException

from .meta import DOCTYPE_REGISTRY
from .security import get_current_user


def require_permission(doctype: str, action: str):
    """FastAPI dependency factory: `Depends(require_permission("Item", "write"))`.
    Administrators (is_superuser) bypass the DocType permission matrix entirely,
    same as the "Administrator" role in Frappe."""

    def checker(user=Depends(get_current_user)):
        if user.is_superuser:
            return user
        role_names = {r.name for r in user.roles}
        perms = DOCTYPE_REGISTRY.get(doctype, {}).get("permissions", {})
        for role in role_names:
            if action in perms.get(role, []):
                return user
        raise HTTPException(403, f"Not permitted: '{action}' on '{doctype}'")

    return checker
