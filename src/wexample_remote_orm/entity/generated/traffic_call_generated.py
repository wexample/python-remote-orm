from __future__ import annotations

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, declared_attr, mapped_column


class TrafficCallGenerated:
    @classmethod
    def get_entity_name(cls) -> str:
        return 'traffic_call'

    @classmethod
    def get_table_name(cls) -> str:
        return 'remote_traffic_call'
    @declared_attr
    def durationMs(cls) -> Mapped[object]:
        return mapped_column('duration_ms', Integer, nullable=False)
    @declared_attr
    def error(cls) -> Mapped[object]:
        return mapped_column(Text, nullable=True)
    @declared_attr
    def excerpt(cls) -> Mapped[object]:
        return mapped_column(Text, nullable=True)
    @declared_attr
    def failed(cls) -> Mapped[object]:
        return mapped_column(Boolean, nullable=False)
    @declared_attr
    def host(cls) -> Mapped[object]:
        return mapped_column(String(255), nullable=False)
    @declared_attr
    def method(cls) -> Mapped[object]:
        return mapped_column(String(16), nullable=False)
    @declared_attr
    def receivedBytes(cls) -> Mapped[object]:
        return mapped_column('received_bytes', Integer, nullable=False)

    @declared_attr
    def remoteKey(cls) -> Mapped[object]:
        return mapped_column('remote_key', String(128), nullable=True)
    @declared_attr
    def sentBytes(cls) -> Mapped[object]:
        return mapped_column('sent_bytes', Integer, nullable=False)
    @declared_attr
    def startedAt(cls) -> Mapped[object]:
        return mapped_column('started_at', DateTime, nullable=False)
    @declared_attr
    def statusCode(cls) -> Mapped[object]:
        return mapped_column('status_code', Integer, nullable=True)
    @declared_attr
    def url(cls) -> Mapped[object]:
        return mapped_column(Text, nullable=False)
