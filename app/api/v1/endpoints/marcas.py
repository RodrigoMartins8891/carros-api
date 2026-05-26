from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.repositories.marca_repository import MarcaRepository
from app.schemas.schemas import MarcaCreate, MarcaRead, MarcaUpdate, MarcaReadWithModelos

router = APIRouter()


@router.get("/", response_model=List[MarcaRead], summary="Listar marcas")
async def list_marcas(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """Retorna todas as marcas cadastradas."""
    repo = MarcaRepository(db)
    return await repo.get_multi(skip=skip, limit=limit)


@router.get("/{marca_id}", response_model=MarcaReadWithModelos, summary="Buscar marca")
async def get_marca(marca_id: int, db: AsyncSession = Depends(get_db)):
    """Retorna uma marca com seus modelos."""
    repo = MarcaRepository(db)
    marca = await repo.get_with_modelos(marca_id)
    if not marca:
        raise HTTPException(status_code=404, detail="Marca não encontrada")
    return marca


@router.post(
    "/",
    response_model=MarcaRead,
    status_code=status.HTTP_201_CREATED,
    summary="Criar marca",
)
async def create_marca(
    data: MarcaCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    """Cria uma nova marca. Requer autenticação."""
    repo = MarcaRepository(db)
    existing = await repo.get_by_nome(data.nome_marca)
    if existing:
        raise HTTPException(status_code=409, detail="Marca já cadastrada")
    return await repo.create(data.model_dump())


@router.put("/{marca_id}", response_model=MarcaRead, summary="Atualizar marca")
async def update_marca(
    marca_id: int,
    data: MarcaUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    """Atualiza uma marca existente. Requer autenticação."""
    repo = MarcaRepository(db)
    marca = await repo.get(marca_id)
    if not marca:
        raise HTTPException(status_code=404, detail="Marca não encontrada")
    return await repo.update(marca, data.model_dump(exclude_none=True))


@router.delete("/{marca_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Deletar marca")
async def delete_marca(
    marca_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    """Remove uma marca (cascade nos modelos e carros). Requer autenticação."""
    repo = MarcaRepository(db)
    marca = await repo.delete(marca_id)
    if not marca:
        raise HTTPException(status_code=404, detail="Marca não encontrada")
