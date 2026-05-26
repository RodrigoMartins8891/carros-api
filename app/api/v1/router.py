from fastapi import APIRouter

from app.api.v1.endpoints import marcas, modelos, carros, ai, auth

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Autenticação"])
api_router.include_router(marcas.router, prefix="/marcas", tags=["Marcas"])
api_router.include_router(modelos.router, prefix="/modelos", tags=["Modelos"])
api_router.include_router(carros.router, prefix="/carros", tags=["Carros"])
api_router.include_router(ai.router, prefix="/ia", tags=["Inteligência Artificial"])
