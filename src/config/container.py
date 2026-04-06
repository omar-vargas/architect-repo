"""Dependency Injection container (IoC) with 3 lifetimes and optional auto-resolution."""

import inspect
import logging
import typing
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, get_origin, get_args

from src.agents.registry import AgentRegistry
from src.config.settings import Settings, load_settings
from src.core.exceptions import ConfigurationError
from src.core.service_registration import ServiceLifetime, ServiceRegistration
from src.infrastructure.azure_openai_client import AzureOpenAIClient, AzureOpenAISettings
from src.infrastructure.azure_search_service import (
    AzureSearchService,
    AzureSearchSettings,
    MultiIndexSearchClient,
)
from src.infrastructure.logging_service import setup_logging
from src.infrastructure.tracing_service import TracingService, initialize_tracing

T = TypeVar("T")


class DIContainer:
    """
    IoC container with 3 lifecycles: SINGLETON, TRANSIENT, SCOPED.
    Supports explicit factory registration and optional auto-resolution by type hints.
    """

    def __init__(self, settings: Optional[Settings] = None, env_file: str = ".env"):
        self._logger = logging.getLogger(self.__class__.__name__)
        try:
            self._settings = settings or load_settings(env_file)
            self._multi_index_client: Optional[MultiIndexSearchClient] = None

            # Registry-based DI: list of ServiceRegistration per type
            self._services: Dict[type, List[ServiceRegistration]] = {}
            self._singleton_cache: Dict[tuple[type, int], Any] = {}  # (type, reg_index) -> instance
            self._scoped_cache: Dict[Any, Dict[tuple[type, int], Any]] = {}  # scope_id -> (type, idx) -> instance

            setup_logging(
                level=self._settings.app.log_level,
                enable_console=True,
                enable_file=bool(self._settings.app.log_file_path),
                log_file_path=self._settings.app.log_file_path,
            )
            initialize_tracing(enabled=self._settings.app.enable_tracing)
            self._logger.info("DI Container initialized successfully")
        except Exception as e:
            raise ConfigurationError(f"Failed to initialize DI container: {e}")

    @property
    def settings(self) -> Settings:
        return self._settings

    # ---------- Registration API ----------

    def add_service(self, service_type: Type[T], factory: Callable[[], T], lifetime: ServiceLifetime) -> None:
        """Register a service with the given lifetime. Permits multiple registrations per type."""
        regs = self._services.setdefault(service_type, [])
        regs.append(ServiceRegistration(factory, lifetime))

    def add_singleton(self, key: Type[T], value: Optional[T | Callable[[], T]] = None) -> None:
        """
        Register singleton. If value is None, uses auto-resolution from constructor type hints.
        value can be a factory, a class (instantiated with no args), or an instance.
        """
        if value is None:
            self.add_service(key, lambda: self._create_instance(key), ServiceLifetime.SINGLETON)
            return
        if isinstance(value, type):
            factory: Callable[[], T] = lambda: value()  # type: ignore[assignment, return-value]
        elif callable(value):
            factory = value  # type: ignore[assignment]
        else:
            factory = lambda: value  # type: ignore[return-value, assignment]
        self.add_service(key, factory, ServiceLifetime.SINGLETON)

    def add_transient(self, key: Type[T], factory: Optional[Callable[[], T]] = None) -> None:
        """Register transient. If factory is None, uses auto-resolution."""
        if factory is None:
            self.add_service(key, lambda: self._create_instance(key), ServiceLifetime.TRANSIENT)
        else:
            self.add_service(key, factory, ServiceLifetime.TRANSIENT)

    def add_scoped(self, key: Type[T], factory: Optional[Callable[[], T]] = None) -> None:
        """Register scoped (one instance per scope). If factory is None, uses auto-resolution."""
        if factory is None:
            self.add_service(key, lambda: self._create_instance(key), ServiceLifetime.SCOPED)
        else:
            self.add_service(key, factory, ServiceLifetime.SCOPED)

    # ---------- Resolution API ----------

    def get_service(self, service_type: Type[T], scope: Optional[Any] = None) -> T | List[T]:
        """
        Resolve service(s). If one registration → returns one instance.
        If N registrations for the same type → returns list of N instances.
        """
        regs = self._services.get(service_type)
        if not regs:
            raise KeyError(f"No registration for type {service_type!r}")
        instances = []
        for idx, reg in enumerate(regs):
            if reg.lifetime == ServiceLifetime.SINGLETON:
                cache_key = (service_type, idx)
                if cache_key not in self._singleton_cache:
                    self._singleton_cache[cache_key] = reg.factory()
                instances.append(self._singleton_cache[cache_key])
            elif reg.lifetime == ServiceLifetime.TRANSIENT:
                instances.append(reg.factory())
            else:  # SCOPED
                if scope is None:
                    raise ValueError("Scoped service requires a non-None scope")
                scope_dict = self._scoped_cache.setdefault(scope, {})
                cache_key = (service_type, idx)
                if cache_key not in scope_dict:
                    scope_dict[cache_key] = reg.factory()
                instances.append(scope_dict[cache_key])
        return instances[0] if len(instances) == 1 else instances

    def get(self, key: Type[T]) -> T:
        """
        Resolve a single dependency by type (backward compatible).
        When there is one registration, returns that instance; when multiple, returns the first.
        """
        result = self.get_service(key)
        if isinstance(result, list):
            return result[0]  # type: ignore[return-value]
        return result  # type: ignore[return-value]

    def _create_instance(self, cls: Type[T]) -> T:
        """
        Auto-resolution by type hints: inspect constructor, resolve each parameter
        from the container. List[X] is resolved as all registered implementations of X.
        """
        try:
            ctor = getattr(cls, "__init__")
            sig = inspect.signature(ctor)
        except (AttributeError, ValueError):
            return cls()
        params = [p for name, p in sig.parameters.items() if name != "self"]
        args = []
        for p in params:
            ann = p.annotation
            if ann is inspect.Parameter.empty:
                raise ValueError(f"Parameter {p.name} of {cls.__name__} has no type annotation")
            # Special: Settings from container (not necessarily registered as type)
            if ann is Settings or (isinstance(ann, type) and issubclass(ann, Settings)):
                args.append(self._settings)
                continue
            origin = get_origin(ann)
            if origin is list:
                item_type = get_args(ann)[0]
                dep = self.get_service(item_type)
                args.append(dep if isinstance(dep, list) else [dep])
            else:
                dep = self.get_service(ann)
                args.append(dep[0] if isinstance(dep, list) else dep)
        return cls(*args)

    # ---------- Legacy / convenience (keep existing logic) ----------

    def get_llm_client(self) -> AzureOpenAIClient:
        try:
            return self.get(AzureOpenAIClient)
        except KeyError:
            llm_settings = AzureOpenAISettings(
                api_key=self._settings.azure_openai.api_key,
                endpoint=self._settings.azure_openai.endpoint,
                deployment_name=self._settings.azure_openai.deployment_name,
                api_version=self._settings.azure_openai.api_version,
            )
            return AzureOpenAIClient(settings=llm_settings)

    def get_search_client(self) -> MultiIndexSearchClient:
        try:
            return self.get(MultiIndexSearchClient)
        except KeyError:
            if self._multi_index_client is None:
                self._multi_index_client = MultiIndexSearchClient(
                    endpoint=self._settings.azure_search.endpoint,
                    api_key=self._settings.azure_search.api_key,
                    semantic_config_name=self._settings.azure_search.semantic_config_name,
                )
            return self._multi_index_client

    def get_index_keys_for_agent(self, agent_name: str) -> list[Optional[str]]:
        mapping = self._settings.azure_search.agent_search_indices
        if agent_name in mapping and mapping[agent_name]:
            return list(mapping[agent_name])
        if agent_name == "project_context" and self._settings.azure_search.index_name_contratos_historicos:
            return ["contratos_historicos"]
        return [None]

    def get_agent_index_names(self, agent_name: str) -> list[str]:
        keys = self.get_index_keys_for_agent(agent_name)
        return [self._resolve_index_name(k) for k in keys]

    def get_agent_index_aliases(self, agent_name: str) -> dict[str, str]:
        """
        Mapa alias -> nombre real de índice para este agente.
        Ej: {"contratos": "contratos-historicos", "pliegos": "epm-documents"}.
        Vacío si no hay AZURE_SEARCH_AGENT_INDEX_ALIASES para el agente.
        """
        mapping = self._settings.azure_search.agent_index_aliases
        if agent_name not in mapping or not mapping[agent_name]:
            return {}
        return {
            alias: self._resolve_index_name(index_key)
            for alias, index_key in mapping[agent_name].items()
        }

    def get_search_service(self, which: Optional[str] = None) -> AzureSearchService:
        index_name = self._resolve_index_name(which)
        search_settings = AzureSearchSettings(
            endpoint=self._settings.azure_search.endpoint,
            api_key=self._settings.azure_search.api_key,
            index_name=index_name,
            semantic_config_name=self._settings.azure_search.semantic_config_name,
        )
        return AzureSearchService(settings=search_settings)

    def _resolve_index_name(self, which: Optional[str]) -> str:
        if not which:
            return self._settings.azure_search.index_name
        if which == "contratos_historicos" and self._settings.azure_search.index_name_contratos_historicos:
            return self._settings.azure_search.index_name_contratos_historicos
        if which in self._settings.azure_search.extra_indices:
            return self._settings.azure_search.extra_indices[which]
        return which

    def get_tracing_service(self) -> TracingService:
        return TracingService(enabled=self._settings.app.enable_tracing)

    def build_agent_registry(self) -> AgentRegistry:
        try:
            return self.get(AgentRegistry)
        except KeyError:
            registry = AgentRegistry()
            self._logger.info("Agent registry not yet populated by registries; returning empty registry")
            return registry

    def create_logger(self, name: str) -> logging.Logger:
        return logging.getLogger(name)


_container: Optional[DIContainer] = None


def get_container(env_file: str = ".env") -> DIContainer:
    global _container
    if _container is None:
        from src.core.registry_manager import RegistryManager
        _container = DIContainer(env_file=env_file)
        RegistryManager.create_registry(_container)
    return _container


def reset_container() -> None:
    global _container
    _container = None
