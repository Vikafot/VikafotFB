from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import CheckConstraint, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

STATUSES = ('draft', 'submitted', 'revision', 'checking', 'commission', 'admitted', 'rejected', 'cancelled', 'expired')

class Application(Base):
    __tablename__ = 'applications'
    __table_args__ = (
        CheckConstraint('status IN (' + ','.join(repr(s) for s in STATUSES) + ')', name='ck_application_status'),
        CheckConstraint('exam_score BETWEEN 0 AND 300', name='ck_exam_score'),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    number: Mapped[str] = mapped_column(String(40), unique=True)
    status: Mapped[str] = mapped_column(String(30), index=True, default='draft')
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(200))
    program: Mapped[str] = mapped_column(String(150), index=True)
    exam_score: Mapped[int]
    documents_complete: Mapped[bool]
    consent: Mapped[bool]
    documents_result: Mapped[bool | None]
    scores_result: Mapped[bool | None]

class History(Base):
    __tablename__ = 'application_history'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    application_id: Mapped[UUID] = mapped_column(ForeignKey('applications.id'), index=True)
    action: Mapped[str] = mapped_column(String(40))
    from_status: Mapped[str | None] = mapped_column(String(30))
    to_status: Mapped[str] = mapped_column(String(30))
    actor_role: Mapped[str] = mapped_column(String(30))
    actor: Mapped[str] = mapped_column(String(200))
    comment: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(server_default=func.now())
