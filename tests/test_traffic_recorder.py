from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import inspect, select
from wexample_orm.entity.abstract_entity import AbstractEntity
from wexample_orm.session.abstract_session_factory import AbstractSessionFactory
from wexample_remote import RemoteCall, RemoteReporter

from wexample_remote_orm import TrafficCall, TrafficRecorder

PHP_EXPORT = Path(__file__).parent.parent / "src" / "wexample_remote_orm" / "data" / "entity" / "traffic_call.json"


@pytest.fixture
def factory(tmp_path) -> AbstractSessionFactory:
    factory = AbstractSessionFactory(dsn=f"sqlite:///{tmp_path / 'app.db'}")
    AbstractEntity.metadata.create_all(factory.get_engine(), tables=[TrafficCall.__table__])
    yield factory
    factory.dispose()


def rows(factory: AbstractSessionFactory) -> list[TrafficCall]:
    with factory.create_session() as session:
        return list(session.scalars(select(TrafficCall).order_by(TrafficCall.id)))


def test_the_table_is_the_one_php_keeps_its_calls_in(factory) -> None:
    export = json.loads(PHP_EXPORT.read_text())
    columns = {column["name"] for column in inspect(factory.get_engine()).get_columns("remote_traffic_call")}

    assert TrafficCall.__tablename__ == export["orm"]["table"] == "remote_traffic_call"
    assert columns == {field["column"] for field in export["orm"]["fields"].values()}


def test_a_call_told_to_the_reporter_is_kept_as_php_keeps_it(factory) -> None:
    recorder = TrafficRecorder(flush_at_exit=False, session_factory=factory)
    reporter = RemoteReporter(listeners=[recorder])
    started_at = datetime(2026, 12, 21, 10, 30, 0, 250000, tzinfo=UTC)

    reporter.failure("ecb", "down", "Signals are not kept.")
    reporter.call(
        RemoteCall(
            duration=152.6,
            excerpt='{"message": "The key s3cr3t-k3y is revoked."}',
            method="get",
            received_bytes=48,
            remote_key="billing",
            secrets=["s3cr3t-k3y"],
            sent_bytes=12,
            started_at=started_at,
            status_code=403,
            url="https://bob:pw@api.billing.test:8443/v1/things?api_key=abc123def&page=2",
        )
    )

    # Nothing written until it is flushed.
    assert rows(factory) == []
    recorder.flush()

    [row] = rows(factory)
    assert (row.remoteKey, row.method, row.host) == ("billing", "GET", "api.billing.test:8443")
    assert row.url == "https://api.billing.test:8443/v1/things?api_key=[redacted]&page=2"
    assert (row.statusCode, row.failed, row.durationMs, row.sentBytes, row.receivedBytes) == (403, True, 153, 12, 48)
    assert row.excerpt == '{"message": "The key [redacted] is revoked."}'
    assert row.error is None
    assert row.startedAt == datetime(2026, 12, 21, 10, 30, 0, 250000)
    # A UUIDv7 made from the time of the call.
    assert row.id.version == 7
    assert abs(datetime.fromtimestamp((row.id.int >> 80) / 1000, UTC) - started_at) < timedelta(milliseconds=1)


def test_what_is_no_request_is_kept_without_a_status(factory) -> None:
    recorder = TrafficRecorder(flush_at_exit=False, session_factory=factory)

    RemoteReporter(listeners=[recorder]).observe("imap", "IMAP", "imaps://mail.example.org:993", lambda operation: None)
    recorder.flush()

    [row] = rows(factory)
    assert (row.statusCode, row.failed, row.host) == (None, False, "mail.example.org:993")


def test_the_calls_are_written_before_too_many_wait(factory) -> None:
    recorder = TrafficRecorder(flush_at_exit=False, session_factory=factory)

    for index in range(1, TrafficRecorder.BUFFER_SIZE):
        recorder.record(RemoteCall(method="GET", remote_key="import", status_code=200, url=f"https://feed.test/page/{index}"))

    assert rows(factory) == []

    recorder.record(RemoteCall(method="GET", remote_key="import", status_code=200, url="https://feed.test/page/last"))

    assert len(rows(factory)) == TrafficRecorder.BUFFER_SIZE


def test_a_host_left_out_or_a_recorder_turned_off_keeps_nothing(factory) -> None:
    recorder = TrafficRecorder(
        excluded_hosts=["hub.test:3000", "*.internal.test"], flush_at_exit=False, session_factory=factory
    )

    for url in ["http://hub.test:3000/.well-known/mercure", "https://cache.internal.test/purge", "https://feed.test/items"]:
        recorder.record(RemoteCall(method="POST", remote_key=None, status_code=200, url=url))

    TrafficRecorder(enabled=False, flush_at_exit=False, session_factory=factory).record(
        RemoteCall(method="GET", remote_key=None, status_code=200, url="https://feed.test/off")
    )
    recorder.flush()

    assert [row.url for row in rows(factory)] == ["https://feed.test/items"]


def test_a_row_that_cannot_be_written_never_fails_the_work(tmp_path, caplog) -> None:
    # A database without the table.
    factory = AbstractSessionFactory(dsn=f"sqlite:///{tmp_path / 'empty.db'}")
    recorder = TrafficRecorder(flush_at_exit=False, logger=logging.getLogger("traffic.test"), session_factory=factory)
    recorder.record(RemoteCall(method="GET", remote_key="demo", status_code=200, url="https://demo.test/"))

    with caplog.at_level(logging.ERROR, logger="traffic.test"):
        recorder.flush()

    assert "could not be kept" in caplog.records[0].getMessage()
    factory.dispose()
