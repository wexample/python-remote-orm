from __future__ import annotations

import atexit
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from wexample_helpers.classes.base_class import BaseClass
from wexample_helpers.classes.field import public_field
from wexample_helpers.classes.private_field import private_field
from wexample_helpers.decorator.base_class import base_class

if TYPE_CHECKING:
    from wexample_orm.session.abstract_session_factory import AbstractSessionFactory
    from wexample_remote.common.remote_call import RemoteCall


_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


@base_class
class TrafficRecorder(BaseClass):
    """Keeps the calls a RemoteReporter tells, a row each, in the table
    symfony-remote-traffic keeps PHP's in (`remote_traffic_call`) — those to a
    host left out (`excluded_hosts`) excepted, and none while it is turned
    off. A listener: `reporter.add_listener(recorder)`.

    They wait in memory and are written together, when BUFFER_SIZE of them
    wait, when `flush()` is called, and when the process ends: a request is not
    slowed by the trace of its own calls. Written in a session of its own: a
    call is recorded around someone else's work, whose session is neither
    committed nor depended on. A row that cannot be written never fails that
    work: it is logged and let go.

    The rows are those PHP writes for the same call: RemoteCall redacts by the
    same rules in both languages. What PHP adds — the app's own maskers
    (symfony-security) — has no Python counterpart: a secret the remote does
    not declare and no parameter name gives away is kept as RemoteCall left it."""

    BUFFER_SIZE = 50

    _buffer: list[RemoteCall] = private_field(description="What waits to be written.", factory=list)
    _excluded_pattern: re.Pattern | None = private_field(
        default=None, description="What the host of a call left out matches."
    )
    enabled: bool = public_field(default=True, description="Whether anything is kept.")
    excluded_hosts: list[str] = public_field(
        factory=list,
        description="Hosts whose calls are not kept, each as the `host` column reads it, "
        "`*` standing for anything: what the process asks at every turn.",
    )
    flush_at_exit: bool = public_field(
        default=True, description="Whether what waits is written when the process ends."
    )
    logger: logging.Logger | None = public_field(
        default=None, description="Where a row that cannot be written is said."
    )
    session_factory: AbstractSessionFactory = public_field(
        description="The database of the app whose table it writes."
    )

    def __attrs_post_init__(self) -> None:
        self._execute_super_attrs_post_init_if_exists()

        if self.excluded_hosts:
            self._excluded_pattern = re.compile(
                "^(?:"
                + "|".join(re.escape(host).replace(r"\*", ".*") for host in self.excluded_hosts)
                + ")$",
                re.IGNORECASE,
            )

        if self.flush_at_exit:
            atexit.register(self.flush)

    def __call__(self, event: Any) -> None:
        """As a listener of a RemoteReporter: the calls, not the signals."""
        from wexample_remote.common.remote_call import RemoteCall

        if isinstance(event, RemoteCall):
            self.record(event)

    def flush(self) -> None:
        """Writes what waits."""
        calls, self._buffer = self._buffer, []

        if not calls:
            return

        from sqlalchemy.exc import SQLAlchemyError

        try:
            with self.session_factory.create_session() as session:
                session.add_all([self._build_row(call) for call in calls])
                session.commit()
        except SQLAlchemyError as exception:
            # The table missing, the connection lost: the calls are not worth what they were made for.
            if self.logger is not None:
                self.logger.error(
                    "The traffic of the remotes could not be kept: %s",
                    exception,
                    extra={"remote_calls": len(calls)},
                )

    def record(self, call: RemoteCall) -> None:
        if not self.enabled or (
            self._excluded_pattern is not None and self._excluded_pattern.match(call.get_host())
        ):
            return

        self._buffer.append(call)

        if len(self._buffer) >= self.BUFFER_SIZE:
            self.flush()

    @staticmethod
    def _build_row(call: RemoteCall) -> Any:
        from uuid_utils.compat import uuid7

        from wexample_remote_orm.entity.traffic_call import TrafficCall

        started_at = call.started_at.astimezone(UTC)

        return TrafficCall(
            # Made from the time of the call, as PHP does: the rows of a same second read in the
            # order the calls were made, whenever each was told.
            id=uuid7(nanoseconds=(started_at - _EPOCH) // timedelta(microseconds=1) * 1000),
            durationMs=round(call.duration),
            error=call.error,
            excerpt=call.excerpt,
            failed=call.is_failure(),
            host=call.get_host()[:255],
            method=call.method[:16],
            receivedBytes=call.received_bytes,
            remoteKey=None if call.remote_key is None else call.remote_key[:128],
            sentBytes=call.sent_bytes,
            # The wall time in UTC, as PHP writes it: a column without a zone.
            startedAt=started_at.replace(tzinfo=None),
            statusCode=call.status_code,
            url=call.url,
        )
