import logging
import os
import time
from typing import Optional
from uuid import uuid4

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import ALGORITHM, JWT_SECRET
from backend.app.api.v1.documents import router as documents_router
from backend.app.api.v1.evaluation import router as evaluation_router
from backend.app.api.v1.feedback import router as feedback_router
from backend.app.api.v1.query import router as query_router
from backend.app.api.v1.trace import router as trace_router
from backend.db.session import SessionLocal, get_db

# Setup Logging config
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="LexTech Agentic RAG Assistant",
    description="A production-grade agentic RAG assistant for legal technology using LangGraph and FastAPI.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to actual frontend domains
    allow_credentials=True,
    allow_headers=["*"],
    allow_methods=["*"],
)

# --- Custom Exception Handlers ---


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    logger.error(f"Validation failure for request: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Request body validation failed.", "errors": exc.errors()},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(Exception)
async def generic_exception_handler(request, exc):
    logger.error(f"Unhandled server error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred."},
    )


# --- Basic & Health Endpoints ---


@app.get("/health", status_code=status.HTTP_200_OK, tags=["System Health"])
async def liveness_check():
    """Liveness check to verify the API server is alive."""
    return {"status": "healthy", "timestamp": time.time()}


@app.get("/ready", status_code=status.HTTP_200_OK, tags=["System Health"])
async def readiness_check():
    """Readiness check verifying database connectivity."""
    try:
        # Check database connectivity
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ready", "services": {"database": "connected"}}
    except Exception as e:
        logger.error(f"Readiness check failed: Database connection error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service connection unavailable.",
        )


# --- Development Auth helper to obtain JWT tokens ---


class TokenRequest(BaseModel):
    user_id: Optional[str] = Field(default=None, description="UUID string of user")
    role: Optional[str] = Field(
        default="user", description="role string: 'user' or 'admin'"
    )


@app.post("/api/v1/auth/token", tags=["Authentication Helper"])
async def generate_auth_token(req: TokenRequest):
    """
    Utility endpoint generating JWT tokens for local API client testing.
    Can issue 'user' or 'admin' roles.
    """
    uid = req.user_id or str(uuid4())
    payload = {
        "sub": uid,
        "role": req.role,
        "exp": time.time() + 86400,  # Token expires in 24 hours
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": uid,
        "role": req.role,
    }


# --- Register Routers ---
app.include_router(query_router, prefix="/api/v1", tags=["Queries"])
app.include_router(documents_router, prefix="/api/v1", tags=["Documents"])
app.include_router(trace_router, prefix="/api/v1", tags=["Traces"])
app.include_router(feedback_router, prefix="/api/v1", tags=["Feedbacks"])
app.include_router(evaluation_router, prefix="/api/v1", tags=["Evaluations"])

# OpenTelemetry FastAPI Instrumentation
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

FastAPIInstrumentor.instrument_app(app)
