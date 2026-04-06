"""Structured logging service."""

import logging
import sys
from typing import Any, Optional


class StructuredLogger:
    """
    Structured logging service for the application.
    
    Provides:
    - Consistent log format
    - Structured context fields
    - Log level configuration
    - Integration points for external logging services
    """

    def __init__(
        self,
        name: str,
        level: str = "INFO",
        enable_console: bool = True,
        enable_file: bool = False,
        log_file_path: Optional[str] = None,
    ):
        """
        Initialize structured logger.
        
        Args:
            name: Logger name (typically module or class name)
            level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            enable_console: Enable console output
            enable_file: Enable file output
            log_file_path: Path to log file (required if enable_file=True)
        """
        self._logger = logging.getLogger(name)
        self._logger.setLevel(getattr(logging, level.upper()))
        
        # Remove existing handlers to avoid duplicates
        self._logger.handlers.clear()

        # Create formatter
        formatter = logging.Formatter(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # Console handler
        if enable_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            self._logger.addHandler(console_handler)

        # File handler
        if enable_file and log_file_path:
            file_handler = logging.FileHandler(log_file_path)
            file_handler.setFormatter(formatter)
            self._logger.addHandler(file_handler)

    def debug(self, message: str, **context: Any) -> None:
        """Log debug message with context."""
        self._logger.debug(self._format_message(message, context))

    def info(self, message: str, **context: Any) -> None:
        """Log info message with context."""
        self._logger.info(self._format_message(message, context))

    def warning(self, message: str, **context: Any) -> None:
        """Log warning message with context."""
        self._logger.warning(self._format_message(message, context))

    def error(self, message: str, **context: Any) -> None:
        """Log error message with context."""
        self._logger.error(self._format_message(message, context))

    def critical(self, message: str, **context: Any) -> None:
        """Log critical message with context."""
        self._logger.critical(self._format_message(message, context))

    def _format_message(self, message: str, context: dict[str, Any]) -> str:
        """
        Format message with context fields.
        
        Args:
            message: Base message
            context: Context fields to include
            
        Returns:
            Formatted message string
        """
        if not context:
            return message

        context_str = " | ".join(f"{k}={v}" for k, v in context.items())
        return f"{message} | {context_str}"

    def get_logger(self) -> logging.Logger:
        """Get underlying logger instance."""
        return self._logger


def setup_logging(
    level: str = "INFO",
    enable_console: bool = True,
    enable_file: bool = False,
    log_file_path: Optional[str] = None,
) -> None:
    """
    Setup root logger configuration for the application.
    
    Args:
        level: Log level
        enable_console: Enable console output
        enable_file: Enable file output
        log_file_path: Path to log file
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))
    
    # Remove existing handlers
    root_logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    if enable_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # File handler
    if enable_file and log_file_path:
        file_handler = logging.FileHandler(log_file_path)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
