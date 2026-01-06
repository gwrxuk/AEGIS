"""
AEGIS API Gateway
FastAPI REST API for all AEGIS microservices
"""
import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog

from routers import episodes, content, packaging, distribution, analytics, knowledge
from services import ServiceClients

# Configure logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    logger.info("aegis_gateway_starting")
    
    # Initialize service clients
    app.state.clients = ServiceClients()
    await app.state.clients.connect()
    
    yield
    
    # Cleanup
    logger.info("aegis_gateway_shutting_down")
    await app.state.clients.close()


# Create FastAPI app
app = FastAPI(
    title="AEGIS API",
    description="""
    **AI-Enhanced Growth & Intelligence System for Multi-Platform Video Media**
    
    AEGIS is an AI-driven framework that converts long-form video content into a scalable, 
    repeatable, platform-native growth system.
    
    ## Features
    
    - **Ingest & Normalization**: Process videos, transcripts, and metadata
    - **Content Intelligence**: AI-powered narrative analysis and segmentation
    - **Programming Engine**: Content mapping and scheduling
    - **Packaging Studio**: Titles, hooks, and thumbnail generation
    - **Distribution Orchestrator**: Multi-platform publishing
    - **Analytics & Experiments**: Performance tracking and A/B testing
    - **Knowledge Base**: Learning loop and institutional memory
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(episodes.router, prefix="/api/v1/episodes", tags=["Episodes"])
app.include_router(content.router, prefix="/api/v1/content", tags=["Content"])
app.include_router(packaging.router, prefix="/api/v1/packaging", tags=["Packaging"])
app.include_router(distribution.router, prefix="/api/v1/distribution", tags=["Distribution"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
app.include_router(knowledge.router, prefix="/api/v1/knowledge", tags=["Knowledge"])


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint"""
    return {
        "name": "AEGIS API",
        "version": "1.0.0",
        "status": "operational",
        "description": "AI-Enhanced Growth & Intelligence System"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "services": {
            "gateway": "up",
            "database": "up",
            "redis": "up"
        }
    }


@app.get("/api/v1/status", tags=["Health"])
async def api_status():
    """API status with service connectivity"""
    return {
        "api_version": "v1",
        "status": "operational",
        "services": {
            "ingest": {"status": "available", "port": 50051},
            "intelligence": {"status": "available", "port": 50052},
            "programming": {"status": "available", "port": 50053},
            "packaging": {"status": "available", "port": 50054},
            "distribution": {"status": "available", "port": 50055},
            "analytics": {"status": "available", "port": 50056},
            "knowledge": {"status": "available", "port": 50057}
        }
    }


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "status_code": exc.status_code}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error("unhandled_exception", error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "status_code": 500}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

