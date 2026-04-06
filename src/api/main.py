"""FastAPI application main entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.routes import poc_estimation


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Args:
        app: FastAPI application
    """
    # Startup
    logger.info("Starting PoC Estimation API...")
    
    # Forzar inicialización del DIContainer para ver logs de registro
    from src.config.container import get_container
    logger.info("Initializing DI Container and registering services...")
    container = get_container()
    logger.info(f"DI Container initialized successfully. Container: {type(container)}")
    
    yield
    # Shutdown
    logger.info("Shutting down PoC Estimation API...")


# Create FastAPI app
app = FastAPI(
    title="PoC Estimation API",
    description=(
        "API for project estimation using AI agents.\n\n"
        "## Features\n"
        "- 2-agent flow (FASE A: Context + FASE B: Classification)\n"
        "- Solution profile generation\n"
        "- Excel workbook structure generation\n"
        "- Confidence scoring\n"
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
# Con allow_origins=["*"] no se debe usar allow_credentials=True (rechazo en navegadores).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(poc_estimation.router)


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "PoC Estimation API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/poc/health",
        "estimate": "/poc/estimate"
    }


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """
    Global exception handler.
    
    Args:
        request: Request
        exc: Exception
        
    Returns:
        JSON response with error details
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
