"""SQL services registry."""

import logging
from typing import Any

from src.core.base_service_registry import BaseServiceRegistry, register_service
from src.core.service_registration import ServiceLifetime
from src.infrastructure.sql_client import SQLClient, SQLSettings
from src.services.historical_sql_context_service import HistoricalSQLContextService


class SQLServicesRegistry(BaseServiceRegistry):
    """Registry for SQL-related services."""
    
    @register_service
    def register_sql_client(self) -> None:
        """Register SQL client as singleton."""
        settings = self.container.settings
        
        # Check if SQL is enabled
        if not hasattr(settings, 'sql') or not settings.sql.enabled:
            return
        
        sql_settings = SQLSettings(
            server=settings.sql.server,
            name=settings.sql.name,
            user=settings.sql.user,
            password=settings.sql.password,
            driver=settings.sql.driver,
            port=settings.sql.port,
            timeout=settings.sql.timeout,
        )
        
        self.container.add_singleton(
            SQLClient,
            lambda: SQLClient(
                settings=sql_settings,
                logger=self.container.create_logger("SQLClient")
            )
        )
    
    @register_service
    def register_historical_context_service(self) -> None:
        """Register historical SQL context service."""
        settings = self.container.settings
        
        # Check if SQL is enabled
        if not hasattr(settings, 'sql') or not settings.sql.enabled:
            return
        
        def factory() -> HistoricalSQLContextService:
            sql_client = self.container.get(SQLClient)
            return HistoricalSQLContextService(
                sql_client=sql_client,
                logger=self.container.create_logger("HistoricalSQLContextService")
            )
        
        self.container.add_singleton(
            HistoricalSQLContextService,
            factory
        )
