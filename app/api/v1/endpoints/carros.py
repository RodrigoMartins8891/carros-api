from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.repositories.carro_repository import CarroRepository
from app.repositories.modelo_repository import ModeloRepository
from app.schemas.schemas import (
    CarroCreate,
    CarroReadFull,
    CarroUpdate,
    PaginatedCarros,
)

router = APIRouter()


@router.get("/", response_model=PaginatedCarros, summary="Listar carros (paginado)")
async def list_carros(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Lista carros com paginação. Inclui modelo e marca completos."""
    repo = CarroRepository(db)
    skip = (page - 1) * page_size
    total = await repo.count()
    items = await repo.get_multi_full(skip=skip, limit=page_size)
    return PaginatedCarros(total=total, page=page, page_size=page_size, items=items)


@router.get("/{carro_id}", response_model=CarroReadFull, summary="Buscar carro")
async def get_carro(carro_id: int, db: AsyncSession = Depends(get_db)):
    repo = CarroRepository(db)
    carro = await repo.get_full(carro_id)
    if not carro:
        raise HTTPException(status_code=404, detail="Carro não encontrado")
    return carro


@router.post(
    "/",
    response_model=CarroReadFull,
    status_code=status.HTTP_201_CREATED,
    summary="Criar carro",
)
async def create_carro(
    data: CarroCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    """Cadastra um novo veículo. Requer autenticação."""
    modelo_repo = ModeloRepository(db)
    if not await modelo_repo.get(data.modelo_id):
        raise HTTPException(status_code=404, detail="Modelo não encontrado")
    repo = CarroRepository(db)
    carro = await repo.create(data.model_dump())
    return await repo.get_full(carro.id)


@router.put("/{carro_id}", response_model=CarroReadFull, summary="Atualizar carro")
async def update_carro(
    carro_id: int,
    data: CarroUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    """Atualiza um veículo existente. Requer autenticação."""
    repo = CarroRepository(db)
    carro = await repo.get(carro_id)
    if not carro:
        raise HTTPException(status_code=404, detail="Carro não encontrado")
    if data.modelo_id:
        modelo_repo = ModeloRepository(db)
        if not await modelo_repo.get(data.modelo_id):
            raise HTTPException(status_code=404, detail="Modelo não encontrado")
    await repo.update(carro, data.model_dump(exclude_none=True))
    return await repo.get_full(carro_id)


@router.delete("/{carro_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Deletar carro")
async def delete_carro(
    carro_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    repo = CarroRepository(db)
    carro = await repo.delete(carro_id)
    if not carro:
        raise HTTPException(status_code=404, detail="Carro não encontrado")
