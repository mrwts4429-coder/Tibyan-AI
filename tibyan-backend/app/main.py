import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1.trees import router as trees_router
from app.api.v1.quiz import router as quiz_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.rag import router as rag_router
from app.api.v1.admin import router as admin_router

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

# Directly register the small set of core API routers.
api_prefix = "/api/v1"
app.include_router(trees_router, prefix=api_prefix)
app.include_router(quiz_router, prefix=api_prefix)
app.include_router(dashboard_router, prefix=api_prefix)
app.include_router(rag_router, prefix=api_prefix)
app.include_router(admin_router, prefix=api_prefix)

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
