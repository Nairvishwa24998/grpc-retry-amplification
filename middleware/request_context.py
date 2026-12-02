from contextvars import ContextVar
from uuid import UUID


current_request_id: ContextVar[UUID | None] = ContextVar(
    "current_request_id", default=None
)
