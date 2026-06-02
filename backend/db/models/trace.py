import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, String, Integer, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.base import Base

class AgentTrace(Base):
    __tablename__ = "agent_traces"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    query_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("queries.id", ondelete="CASCADE"),
        nullable=False,
    )
    step_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )
    input_json: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        name="input",
        nullable=True,
        default=dict,
    )
    output_json: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        name="output",
        nullable=True,
        default=dict,
    )
    latency_ms: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    query: Mapped["Query"] = relationship(
        "Query",
        back_populates="agent_traces",
    )
