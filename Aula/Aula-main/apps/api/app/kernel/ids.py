from uuid import uuid4


def new_id() -> str:
    """Runtime id seam; replace with UUIDv7 in the PostgreSQL adapter."""

    return str(uuid4())
