from __future__ import annotations

from wexample_orm.entity.abstract_entity import AbstractEntity

from wexample_remote_orm.entity.generated.traffic_call_generated import (
    TrafficCallGenerated,
)

__all__ = ["TrafficCall", "TrafficCallGenerated"]


class TrafficCall(TrafficCallGenerated, AbstractEntity):
    pass
