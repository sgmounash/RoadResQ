from datetime import datetime, timezone
from typing import Any

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def base_document(document_id: str) -> dict[str, Any]:
    return {
        "_id": document_id,
        "created_at": utc_now(),
        "updated_at": utc_now(),
    }
