from fastapi import APIRouter
from app.api.v1.trees import router as trees_router
from app.api.v1.quiz import router as quiz_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.rag import router as rag_router
from app.api.v1.admin import router as admin_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(trees_router)
api_v1_router.include_router(quiz_router)
api_v1_router.include_router(dashboard_router)
api_v1_router.include_router(rag_router)
api_v1_router.include_router(admin_router)
