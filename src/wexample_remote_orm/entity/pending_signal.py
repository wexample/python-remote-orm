from __future__ import annotations

from wexample_orm.entity.abstract_entity import AbstractEntity

from wexample_remote_orm.entity.generated.pending_signal_generated import (
    PendingSignalGenerated,
)

__all__ = ["PendingSignal", "PendingSignalGenerated"]


class PendingSignal(PendingSignalGenerated, AbstractEntity):
    pass
