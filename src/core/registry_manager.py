"""
Registry manager: discovers and runs all service registries.

On create_registry(container), every .py module under registries/ is loaded;
classes that inherit from BaseServiceRegistry (and are not the base itself)
are instantiated with the container. Their __init__ calls register_all_services(),
which runs each method decorated with @register_service.
"""

import importlib
import inspect
import logging
import pkgutil

from src.core.base_service_registry import BaseServiceRegistry


logger = logging.getLogger(__name__)


class RegistryManager:
    """
    Entry point for registry-based registration.
    Discovers registries by convention: all modules in registries/ and
    classes that inherit from BaseServiceRegistry.
    """

    def __init__(self, container: object) -> None:
        self.container = container
        self.registered_services: list[object] = []

    @classmethod
    def create_registry(cls, container: object) -> "RegistryManager":
        """
        Static entry point: create manager and run discovery.
        Scans registries/, instantiates each BaseServiceRegistry subclass (which triggers registration).
        """
        registry = cls(container)
        registry._register_all()
        return registry

    def _register_all(self) -> None:
        """Scan registries package and auto-register each Registry class."""
        try:
            import src.registries as registries_pkg
        except ImportError:
            logger.warning("No src.registries package found; skipping registry discovery")
            return

        prefix = registries_pkg.__name__ + "."
        modnames = [
            m for _, m, _ in pkgutil.iter_modules(registries_pkg.__path__, prefix)
            if not m.split(".")[-1].startswith("_")
        ]
        # Deterministic order: clients before agents (agents depend on LLM/Search)
        modnames.sort(key=lambda n: (0 if "client" in n.lower() else 1, n))
        for modname in modnames:
            try:
                module = importlib.import_module(modname)
            except Exception as e:
                logger.warning("Failed to import registry module %s: %s", modname, e)
                continue
            for _, cls_obj in inspect.getmembers(module, predicate=inspect.isclass):
                if not issubclass(cls_obj, BaseServiceRegistry) or cls_obj is BaseServiceRegistry:
                    continue
                try:
                    instance = cls_obj(self.container)
                    self.registered_services.append(instance)
                    logger.info("Registered services from %s", cls_obj.__name__)
                except Exception as e:
                    logger.exception("Error instantiating registry %s: %s", cls_obj.__name__, e)
                    raise
