"""Service registration and lifetime for the IoC container."""

from enum import Enum
from typing import Any, Callable


class ServiceLifetime(str, Enum):
    """Lifecycle of a registered service."""

    SINGLETON = "singleton"
    TRANSIENT = "transient"
    SCOPED = "scoped"


class ServiceRegistration:
    """Stores factory and lifetime for one registration."""

    __slots__ = ("factory", "lifetime")

    def __init__(self, factory: Callable[[], Any], lifetime: ServiceLifetime) -> None:
        self.factory = factory
        self.lifetime = lifetime
