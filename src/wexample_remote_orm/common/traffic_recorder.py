from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from wexample_helpers.classes.field import public_field
from wexample_helpers.classes.private_field import private_field
from wexample_helpers.decorator.base_class import base_class

from wexample_remote_orm.common.abstract_recorder import AbstractRecorder

if TYPE_CHECKING:
    from wexample_remote.common.remote_call import RemoteCall


@base_class
class TrafficRecorder(AbstractRecorder):
    """Keeps the calls a RemoteReporter tells, a row each, in the table
    symfony-remote-traffic keeps PHP's in (`remote_traffic_call`) — those to a
    host left out (`excluded_hosts`) excepted, and none while it is turned
    off. A listener: `reporter.add_listener(recorder)`.

    The rows are those PHP writes for the same call: RemoteCall redacts by the
    same rules in both languages. What PHP adds — the app's own maskers
    (symfony-security) — has no Python counterpart: a secret the remote does
    not declare and no parameter name gives away is kept as RemoteCall left it."""

    _excluded_pattern: re.Pattern | None = private_field(
        default=None, description="What the host of a call left out matches."
    )
    enabled: bool = public_field(default=True, description="Whether anything is kept.")
    excluded_hosts: list[str] = public_field(
        factory=list,
        description="Hosts whose calls are not kept, each as the `host` column reads it, "
        "`*` standing for anything: what the process asks at every turn.",
    )

    def __attrs_post_init__(self) -> None:
        super().__attrs_post_init__()

        if self.excluded_hosts:
            self._excluded_pattern = re.compile(
                "^(?:"
                + "|".join(re.escape(host).replace(r"\*", ".*") for host in self.excluded_hosts)
                + ")$",
                re.IGNORECASE,
            )

    def record(self, call: RemoteCall) -> None:
        if not self.enabled or (
            self._excluded_pattern is not None and self._excluded_pattern.match(call.get_host())
        ):
            return

        super().record(call)

    def _accepts(self, event: Any) -> bool:
        from wexample_remote.common.remote_call import RemoteCall

        return isinstance(event, RemoteCall)

    def _build_row(self, call: RemoteCall) -> Any:
        from wexample_remote_orm.entity.traffic_call import TrafficCall

        return TrafficCall(
            id=self._create_id(call.started_at),
            durationMs=round(call.duration),
            error=call.error,
            excerpt=call.excerpt,
            failed=call.is_failure(),
            host=call.get_host()[:255],
            method=call.method[:16],
            receivedBytes=call.received_bytes,
            remoteKey=None if call.remote_key is None else call.remote_key[:128],
            sentBytes=call.sent_bytes,
            startedAt=self._to_column(call.started_at),
            statusCode=call.status_code,
            url=call.url,
        )

    def _describe(self) -> str:
        return "The traffic of the remotes"
