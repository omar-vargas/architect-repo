"""Base service registry and decorator for dependency registration.

Registries are discovered by convention (in registries/) and register
services into the container via methods decorated with @register_service.
"""

import inspect
import logging
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


def register_service(func: F) -> F:
    """
    Decorator that marks a method as a registration method.
    Only methods with this decorator are executed by register_all_services().
    """
    func._is_register_service = True  # type: ignore[attr-defined]
    return func


class BaseServiceRegistry:
    """
    Base class for all service registries.

    Subclasses define one or more methods decorated with @register_service
    that call container.add_transient(), add_singleton(), or add_scoped().
    On __init__, register_all_services() runs those methods via introspection.
    """

    def __init__(self, container: Any) -> None:
        """
        Initialize the registry and run all @register_service methods.

        Args:
            container: Dependency container (DIContainer) to register services into.
        """
        self.container = container
        self.register_all_services()

    def register_all_services(self) -> None:
        """
        Introspect the subclass and run every method that has
        _is_register_service == True (set by @register_service).
        """
        for _, method in inspect.getmembers(self, predicate=inspect.ismethod):
            if getattr(method, "_is_register_service", False):
                try:
                    method()
                    logging.getLogger(self.__class__.__name__).info(
                        "Servicio registrado: %s", method.__name__
                    )
                except Exception as e:
                    logging.getLogger(self.__class__.__name__).error(
                        "Error registrando '%s': %s", method.__name__, e
                    )
                    raise
