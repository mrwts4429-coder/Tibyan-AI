import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.api.v1.router import api_v1_router

logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("tibyan_app")

app = FastAPI(
    title="تبيان AI | Tibyan AI API",
    description="منصة تبيان لتحويل مباحث الفقه وأصوله إلى شجرات قرار تفاعلية موثقة مع نظام اختبار آمن",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# CORS Middleware
origins = [o for o in settings.cors_origins_list if o != "*"]  # wildcard is never allowed
if settings.ENVIRONMENT == "development" and "http://localhost:5173" not in origins:
    origins.append("http://localhost:5173")  # Vite dev server, development only

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,  # auth is a Bearer header, not cookies
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# Include API v1 Router
app.include_router(api_v1_router)

@app.get("/", tags=["Health"])
async def root():
    return {
        "project": "تبيان AI | Tibyan AI",
        "version": "1.0.0",
        "status": "operational",
        "description": "منصة تعليمية إسلامية تفاعلية للتشجير الفقهي والاختبار البصري"
    }

@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "embedding_model": settings.EMBEDDING_MODEL,
        "embedding_dimensions": settings.EMBEDDING_DIMENSIONS
    }
