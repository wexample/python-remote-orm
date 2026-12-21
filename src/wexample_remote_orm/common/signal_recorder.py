from __future__ import annotations

from typing import TYPE_CHECKING, Any

from wexample_helpers.decorator.base_class import base_class

from wexample_remote_orm.common.abstract_recorder import AbstractRecorder

if TYPE_CHECKING:
    from wexample_remote.common.remote_signal import RemoteSignal


@base_class
class SignalRecorder(AbstractRecorder):
    """Leaves the signals a RemoteReporter tells — failure, anomaly, recovery —
    in the table symfony-monitoring reads them from (`monitoring_pending_signal`):
    the Symfony application turns them into incidents, every minute, as it does
    its own. A listener: `reporter.add_listener(recorder)`.

    A failure or an anomaly is written at once, with what waits before it: an
    incident is not held back by a buffer. A recovery comes with every call
    that works (RemoteGuard): of those of one remote, code and fingerprint,
    only the last waits, written with the next failure or when the buffer is
    written — never after a failure it came before."""

    def record(self, signal: RemoteSignal) -> None:
        from wexample_remote.enum.remote_signal_kind import RemoteSignalKind

        if signal.kind == RemoteSignalKind.RECOVERY:
            self._buffer = [
                waiting
                for waiting in self._buffer
                if not (
                    waiting.kind == RemoteSignalKind.RECOVERY
                    and (waiting.remote_key, waiting.code, waiting.fingerprint)
                    == (signal.remote_key, signal.code, signal.fingerprint)
                )
            ]
            super().record(signal)

            return

        self._buffer.append(signal)
        self.flush()

    def _accepts(self, event: Any) -> bool:
        from wexample_remote.common.remote_signal import RemoteSignal

        return isinstance(event, RemoteSignal)

    def _build_row(self, signal: RemoteSignal) -> Any:
        from wexample_remote_orm.entity.pending_signal import PendingSignal

        return PendingSignal(
            id=self._create_id(signal.occurred_at),
            code=signal.code[:128],
            context=dict(signal.context),
            fingerprint=None if signal.fingerprint is None else signal.fingerprint[:255],
            kind=signal.kind.value,
            message=signal.message,
            occurredAt=self._to_column(signal.occurred_at),
            remoteKey=signal.remote_key[:128],
        )

    def _describe(self) -> str:
        return "The signals of the remotes"
