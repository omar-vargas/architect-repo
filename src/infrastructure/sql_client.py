"""Cliente SQL reutilizable para conexiones a Azure SQL Server.

Proporciona:
- Pool de conexiones
- Queries parametrizadas
- Manejo de errores
- Logging
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, Optional

from pydantic import BaseModel, Field


class SQLSettings(BaseModel):
    """Configuración para conexión SQL."""
    
    server: str = Field(..., description="SQL Server hostname")
    name: str = Field(..., description="Database name")
    user: str = Field(..., description="SQL username")
    password: str = Field(..., description="SQL password")
    driver: str = Field(
        default="ODBC Driver 18 for SQL Server",
        description="ODBC driver"
    )
    port: int = Field(default=1433, description="SQL Server port")
    timeout: int = Field(default=30, description="Connection timeout in seconds")


class SQLClient:
    """Cliente SQL para Azure SQL Server con soporte async."""
    
    def __init__(
        self,
        settings: SQLSettings,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize SQL client.
        
        Args:
            settings: SQL connection settings
            logger: Optional logger
        """
        self._settings = settings
        self._logger = logger or logging.getLogger(self.__class__.__name__)
        self._connection_string = self._build_connection_string()
    
    def _build_connection_string(self) -> str:
        """Build ODBC connection string matching working script."""
        return (
            f"DRIVER={{{self._settings.driver}}};"
            f"SERVER={self._settings.server},{self._settings.port};"
            f"DATABASE={self._settings.name};"
            f"UID={self._settings.user};"
            f"PWD={self._settings.password};"
            "Encrypt=yes;"
            "TrustServerCertificate=no;"
            f"Connection Timeout={self._settings.timeout};"
        )
    
    @asynccontextmanager
    async def get_connection(self) -> AsyncGenerator[Any, None]:
        """
        Get a database connection (context manager).
        
        Yields:
            pyodbc connection
        """
        try:
            import pyodbc
        except ImportError as e:
            self._logger.error("pyodbc not installed")
            raise ImportError(
                "pyodbc is required for SQL operations. Install with: pip install pyodbc"
            ) from e
        
        conn = None
        try:
            self._logger.debug(f"Connecting to SQL Server: {self._settings.server}/{self._settings.name}")
            conn = pyodbc.connect(self._connection_string)
            yield conn
        except Exception as e:
            self._logger.error(f"SQL connection failed: {e}")
            raise
        finally:
            if conn:
                conn.close()
                self._logger.debug("SQL connection closed")
    
    async def execute_query(
        self,
        query: str,
        params: Optional[tuple] = None,
        fetch_all: bool = True
    ) -> list[dict[str, Any]]:
        """
        Execute a SELECT query and return results as list of dicts.
        
        Args:
            query: SQL SELECT query
            params: Query parameters (optional)
            fetch_all: If True, fetch all rows; if False, fetch one
            
        Returns:
            List of dictionaries (column_name -> value)
        """
        async with self.get_connection() as conn:
            cursor = conn.cursor()
            
            try:
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                
                # Get column names
                columns = [col[0] for col in cursor.description] if cursor.description else []
                
                # Fetch results
                if fetch_all:
                    rows = cursor.fetchall()
                else:
                    row = cursor.fetchone()
                    rows = [row] if row else []
                
                # Convert to list of dicts
                results = []
                for row in rows:
                    row_dict = {}
                    for i, col_name in enumerate(columns):
                        value = row[i]
                        # Convert datetime to ISO string
                        if hasattr(value, 'isoformat'):
                            value = value.isoformat()
                        row_dict[col_name] = value
                    results.append(row_dict)
                
                self._logger.debug(f"Query returned {len(results)} rows")
                return results
                
            except Exception as e:
                self._logger.error(f"Query execution failed: {e}")
                raise
    
    async def execute_scalar(
        self,
        query: str,
        params: Optional[tuple] = None
    ) -> Any:
        """
        Execute query and return single scalar value.
        
        Args:
            query: SQL query returning single value
            params: Query parameters (optional)
            
        Returns:
            Single value or None
        """
        results = await self.execute_query(query, params, fetch_all=False)
        if results and len(results) > 0:
            first_row = results[0]
            # Return first column value
            return list(first_row.values())[0] if first_row else None
        return None
    
    async def test_connection(self) -> bool:
        """
        Test database connection.
        
        Returns:
            True if connection successful
        """
        try:
            result = await self.execute_scalar("SELECT 1 AS test")
            return result == 1
        except Exception as e:
            self._logger.error(f"Connection test failed: {e}")
            return False
