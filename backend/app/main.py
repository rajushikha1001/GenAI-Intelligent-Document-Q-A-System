"""
FastAPI application entry point.

Configures the application, middleware, routes, and startup/shutdown events.
This is the main entry point that uvicorn loads to run the server.
"""

import structlog
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.api.routes import router
from app.api.dependencies import get_vector_store


# Configure structured logging for production-ready log output
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler for startup and shutdown events.
    
    On startup:
    - Creates required directories for uploads and data persistence
    - Initializes the vector store connection
    - Logs application configuration
    
    On shutdown:
    - Performs cleanup tasks
    - Ensures graceful connection closure
    """
    settings = get_settings()
    
    # Startup: Create required directories
    logger.info(
        "starting_application",
        environment=settings.environment,
        debug=settings.debug
    )
    
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
    
    # Initialize vector store to ensure it's ready
    vector_store = get_vector_store()
    logger.info(
        "vector_store_initialized",
        persist_dir=settings.chroma_persist_dir,
        collection=settings.collection_name
    )
    
    yield  # Application runs here
    
    # Shutdown: Cleanup
    logger.info("shutting_down_application")


# Create FastAPI application instance
app = FastAPI(
    title="Document Q&A API",
    description="Production-ready RAG system for document question-answering",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",      # Swagger UI
    redoc_url="/redoc",    # ReDoc documentation
)

# Configure CORS middleware for frontend communication
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """
    Health check endpoint for container orchestration.
    
    Used by Docker, Kubernetes, and load balancers to verify
    the application is running and ready to accept requests.
    """
    return {
        "status": "healthy",
        "environment": settings.environment
    }
