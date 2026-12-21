from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import inspect, select
from wexample_orm.entity.abstract_entity import AbstractEntity
from wexample_orm.session.abstract_session_factory import AbstractSessionFactory
from wexample_remote import RemoteGuard, RemoteReporter, RemoteStatus
from wexample_remote.common.abstract_remote import AbstractRemote

from wexample_remote_orm import PendingSignal, SignalRecorder

PHP_EXPORT = Path(__file__).parent.parent / "src" / "wexample_remote_orm" / "data" / "entity" / "pending_signal.json"


@pytest.fixture
def factory(tmp_path) -> AbstractSessionFactory:
    factory = AbstractSessionFactory(dsn=f"sqlite:///{tmp_path / 'app.db'}")
    AbstractEntity.metadata.create_all(factory.get_engine(), tables=[PendingSignal.__table__])
    yield factory
    factory.dispose()


def rows(factory: AbstractSessionFactory) -> list[PendingSignal]:
    with factory.create_session() as session:
        return list(session.scalars(select(PendingSignal).order_by(PendingSignal.id)))


def test_a_failure_is_left_at_once_as_symfony_reads_it(factory) -> None:
    reporter = RemoteReporter(listeners=[SignalRecorder(flush_at_exit=False, session_factory=factory)])

    reporter.failure("tabpfn", "call_failed", "HTTP 503 returned by api.priorlabs.ai.", {"exception": "GatewayError"}, "fit")

    [row] = rows(factory)
    assert (row.remoteKey, row.kind, row.code, row.fingerprint) == ("tabpfn", "failure", "call_failed", "fit")
    assert (row.message, row.context) == ("HTTP 503 returned by api.priorlabs.ai.", {"exception": "GatewayError"})
    assert abs(row.occurredAt - datetime.now(UTC).replace(tzinfo=None)).total_seconds() < 5
    assert row.id.version == 7


def test_signals_of_other_codes_keep_their_own_recovery(factory) -> None:
    recorder = SignalRecorder(flush_at_exit=False, session_factory=factory)
    reporter = RemoteReporter(listeners=[recorder])

    reporter.recovery("tabpfn", "call_failed")
    reporter.recovery("tabpfn", "down")
    reporter.recovery("tabpfn", "call_failed")
    recorder.flush()

    assert sorted(row.code for row in rows(factory)) == ["call_failed", "down"]


def test_the_recoveries_of_every_working_call_wait_as_one_and_never_after_a_failure(factory) -> None:
    recorder = SignalRecorder(flush_at_exit=False, session_factory=factory)
    guard = RemoteGuard(reporter=RemoteReporter(listeners=[recorder]))

    for _ in range(10):
        guard.attempt(TabPfnRemote(), lambda: "fitted")

    # Waiting, and as one.
    assert rows(factory) == []

    def failing() -> str:
        raise ConnectionError("Connection refused")

    guard.attempt(TabPfnRemote(), failing, "fallback")

    # The recovery that came before the failure is written with it, before it.
    assert [(row.kind, row.code) for row in rows(factory)] == [("recovery", "call_failed"), ("failure", "call_failed")]

    guard.attempt(TabPfnRemote(), lambda: "fitted")
    recorder.flush()

    assert [row.kind for row in rows(factory)] == ["recovery", "failure", "recovery"]


def test_the_table_is_the_one_symfony_monitoring_reads(factory) -> None:
    export = json.loads(PHP_EXPORT.read_text())
    columns = {column["name"] for column in inspect(factory.get_engine()).get_columns("monitoring_pending_signal")}

    assert PendingSignal.__tablename__ == export["orm"]["table"] == "monitoring_pending_signal"
    assert columns == {field["column"] for field in export["orm"]["fields"].values()}


class TabPfnRemote(AbstractRemote):
    def check_status(self) -> RemoteStatus:
        return RemoteStatus.up()

    def get_key(self) -> str:
        return "tabpfn"
