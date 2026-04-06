"""Cross-cutting concern decorators for retry, logging, and tracing."""

import asyncio
import functools
import logging
from typing import Any, Callable, TypeVar, cast

from src.core.exceptions import LLMRateLimitError, SearchConnectionError

T = TypeVar("T")


def retry(
    max_attempts: int = 3,
    delay_seconds: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator to retry a function on failure with exponential backoff.
    
    Args:
        max_attempts: Maximum number of retry attempts
        delay_seconds: Initial delay between retries
        backoff_factor: Multiplier for delay after each retry
        exceptions: Tuple of exception types to catch and retry
        
    Returns:
        Decorated function
        
    Example:
        @retry(max_attempts=3, exceptions=(LLMRateLimitError,))
        async def call_llm():
            ...
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> T:
            logger = logging.getLogger(func.__module__)
            last_exception: Exception | None = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt == max_attempts:
                        logger.error(
                            f"{func.__name__} failed after {max_attempts} attempts: {e}"
                        )
                        raise
                    
                    wait_time = delay_seconds * (backoff_factor ** (attempt - 1))
                    logger.warning(
                        f"{func.__name__} attempt {attempt}/{max_attempts} failed: {e}. "
                        f"Retrying in {wait_time:.1f}s..."
                    )
                    await asyncio.sleep(wait_time)
            
            # Should never reach here, but just in case
            if last_exception:
                raise last_exception
            raise RuntimeError("Retry logic error")
        
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> T:
            logger = logging.getLogger(func.__module__)
            last_exception: Exception | None = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt == max_attempts:
                        logger.error(
                            f"{func.__name__} failed after {max_attempts} attempts: {e}"
                        )
                        raise
                    
                    wait_time = delay_seconds * (backoff_factor ** (attempt - 1))
                    logger.warning(
                        f"{func.__name__} attempt {attempt}/{max_attempts} failed: {e}. "
                        f"Retrying in {wait_time:.1f}s..."
                    )
                    import time
                    time.sleep(wait_time)
            
            if last_exception:
                raise last_exception
            raise RuntimeError("Retry logic error")
        
        # Return appropriate wrapper based on whether function is async
        if asyncio.iscoroutinefunction(func):
            return cast(Callable[..., T], async_wrapper)
        else:
            return cast(Callable[..., T], sync_wrapper)
    
    return decorator


def log_execution(logger: logging.Logger | None = None) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator to log function execution (entry, exit, duration, errors).
    
    Args:
        logger: Optional logger (uses function's module logger if not provided)
        
    Returns:
        Decorated function
        
    Example:
        @log_execution()
        async def process_data():
            ...
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        nonlocal logger
        if logger is None:
            logger = logging.getLogger(func.__module__)
        
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> T:
            import time
            start_time = time.time()
            
            logger.debug(f"Entering {func.__name__}")
            
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                logger.debug(f"Exiting {func.__name__} (duration: {duration:.3f}s)")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"{func.__name__} failed after {duration:.3f}s: {type(e).__name__}: {e}"
                )
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> T:
            import time
            start_time = time.time()
            
            logger.debug(f"Entering {func.__name__}")
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.debug(f"Exiting {func.__name__} (duration: {duration:.3f}s)")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"{func.__name__} failed after {duration:.3f}s: {type(e).__name__}: {e}"
                )
                raise
        
        if asyncio.iscoroutinefunction(func):
            return cast(Callable[..., T], async_wrapper)
        else:
            return cast(Callable[..., T], sync_wrapper)
    
    return decorator


def trace_span(span_name: str | None = None) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator to create a tracing span around function execution.
    
    Args:
        span_name: Optional span name (uses function name if not provided)
        
    Returns:
        Decorated function
        
    Example:
        @trace_span("agent_execution")
        async def execute_agent():
            ...
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        nonlocal span_name
        if span_name is None:
            span_name = func.__name__
        
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> T:
            from src.infrastructure.tracing_service import get_tracer
            tracer = get_tracer()
            
            span_id = tracer.start_span(span_name, metadata={"function": func.__name__})
            
            try:
                result = await func(*args, **kwargs)
                tracer.end_span(span_id, status="success")
                return result
            except Exception as e:
                tracer.record_exception(span_id, e)
                tracer.end_span(span_id, status="error")
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> T:
            from src.infrastructure.tracing_service import get_tracer
            tracer = get_tracer()
            
            span_id = tracer.start_span(span_name, metadata={"function": func.__name__})
            
            try:
                result = func(*args, **kwargs)
                tracer.end_span(span_id, status="success")
                return result
            except Exception as e:
                tracer.record_exception(span_id, e)
                tracer.end_span(span_id, status="error")
                raise
        
        if asyncio.iscoroutinefunction(func):
            return cast(Callable[..., T], async_wrapper)
        else:
            return cast(Callable[..., T], sync_wrapper)
    
    return decorator
