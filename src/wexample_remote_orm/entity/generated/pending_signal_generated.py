from __future__ import annotations

from sqlalchemy import JSON, DateTime, String, Text
from sqlalchemy.orm import Mapped, declared_attr, mapped_column


class PendingSignalGenerated:
    @classmethod
    def get_entity_name(cls) -> str:
        return 'pending_signal'

    @classmethod
    def get_table_name(cls) -> str:
        return 'monitoring_pending_signal'
    @declared_attr
    def code(cls) -> Mapped[object]:
        return mapped_column(String(128), nullable=False)
    @declared_attr
    def context(cls) -> Mapped[object]:
        return mapped_column(JSON, nullable=False)
    @declared_attr
    def fingerprint(cls) -> Mapped[object]:
        return mapped_column(String(255), nullable=True)
    @declared_attr
    def kind(cls) -> Mapped[object]:
        return mapped_column(String(16), nullable=False)
    @declared_attr
    def message(cls) -> Mapped[object]:
        return mapped_column(Text, nullable=False)
    @declared_attr
    def occurredAt(cls) -> Mapped[object]:
        return mapped_column('occurred_at', DateTime, nullable=False)

    @declared_attr
    def remoteKey(cls) -> Mapped[object]:
        return mapped_column('remote_key', String(128), nullable=False)
