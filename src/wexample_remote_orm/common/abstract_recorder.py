from __future__ import annotations

import atexit
import logging
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import UUID

from wexample_helpers.classes.base_class import BaseClass
from wexample_helpers.classes.field import public_field
from wexample_helpers.classes.private_field import private_field
from wexample_helpers.decorator.base_class import base_class

if TYPE_CHECKING:
    from wexample_orm.session.abstract_session_factory import AbstractSessionFactory

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


@base_class
class AbstractRecorder(BaseClass):
    """A listener of RemoteReporter writing what it is told in a table a Symfony
    application declares, through the entity generated from its export.

    What it keeps waits in memory and is written together, when BUFFER_SIZE of
    them wait, when `flush()` is called, and when the process ends. Written in
    a session of its own: it is told around someone else's work, whose session
    is neither committed nor depended on. A row that cannot be written never
    fails that work: it is logged and let go."""

    BUFFER_SIZE = 50

    _buffer: list[Any] = private_field(description="What waits to be written.", factory=list)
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

        if self.flush_at_exit:
            atexit.register(self.flush)

    def __call__(self, event: Any) -> None:
        if self._accepts(event):
            self.record(event)

    def flush(self) -> None:
        """Writes what waits."""
        events, self._buffer = self._buffer, []

        if not events:
            return

        from sqlalchemy.exc import SQLAlchemyError

        try:
            with self.session_factory.create_session() as session:
                session.add_all([self._build_row(event) for event in events])
                session.commit()
        except SQLAlchemyError as exception:
            # The table missing, the connection lost: what was told is not worth the work it is told around.
            if self.logger is not None:
                self.logger.error(
                    "%s could not be kept: %s",
                    self._describe(),
                    exception,
                    extra={"remote_rows": len(events)},
                )

    def record(self, event: Any) -> None:
        self._buffer.append(event)

        if len(self._buffer) >= self.BUFFER_SIZE:
            self.flush()

    @staticmethod
    def _create_id(moment: datetime) -> UUID:
        """A UUIDv7 made from when it happened, as PHP makes it: the rows of a
        same second read in the order they happened, whenever each was told."""
        from uuid_utils.compat import uuid7

        return uuid7(nanoseconds=(moment.astimezone(UTC) - _EPOCH) // timedelta(microseconds=1) * 1000)

    @staticmethod
    def _to_column(moment: datetime) -> datetime:
        """The wall time in UTC, as PHP writes it: a column without a zone."""
        return moment.astimezone(UTC).replace(tzinfo=None)

    def _accepts(self, event: Any) -> bool:
        self._raise_not_implemented_error()

    def _build_row(self, event: Any) -> Any:
        self._raise_not_implemented_error()

    def _describe(self) -> str:
        """What it keeps, as a log line names it."""
        self._raise_not_implemented_error()
