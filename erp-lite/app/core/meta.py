"""A minimal stand-in for Frappe's DocType metadata registry.

Every business object (a "DocType") registers itself here with the roles
allowed to read/write/create/delete/submit it. The permission layer and the
generic CRUD router both read from this single source of truth, so adding a
new module only means registering it here -- no separate ACL table to sync.
"""

DOCTYPE_REGISTRY: dict[str, dict] = {}


def register_doctype(name: str, module: str, permissions: dict[str, list[str]]):
    def wrapper(model):
        DOCTYPE_REGISTRY[name] = {"model": model, "module": module, "permissions": permissions}
        return model

    return wrapper
