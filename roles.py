ROLES = {
    "admin": "ADMIN",
    "manager": "MANAGER",
    "auditor": "AUDITOR",
    "employee": "REQUESTER"
}


def can_approve(role):
    return role in ["ADMIN", "MANAGER"]


def can_revoke(role):
    return role in ["ADMIN"]


def can_create(role):
    return role in [
        "ADMIN",
        "MANAGER",
        "REQUESTER"
    ]


def can_view_all(role):
    return role in [
        "ADMIN",
        "MANAGER",
        "AUDITOR"
    ]