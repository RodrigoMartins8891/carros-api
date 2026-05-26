from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.repositories.modelo_repository import ModeloRepository
from app.repositories.marca_repository import MarcaRepository
from app.schemas.schemas import (
    ModeloCreate,
    ModeloRead,
    ModeloUpdate,
    ModeloReadWithMarca,
    ModelosFrontendResponse,
    ModeloFrontendItem,
)

router = APIRouter()


def _format_currency_br(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@router.get("/", response_model=List[ModeloReadWithMarca], summary="Listar modelos")
async def list_modelos(
    skip: int = 0,
    limit: int = 100,
    marca_id: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Lista modelos com dados da marca. Aceita filtro por marca_id."""
    repo = ModeloRepository(db)
    if marca_id:
        return await repo.get_by_marca(marca_id)
    return await repo.get_all_with_marca(skip=skip, limit=limit)


@router.get(
    "/frontend",
    response_model=ModelosFrontendResponse,
    summary="Listagem otimizada para front-end",
    tags=["Frontend"],
)
async def list_modelos_frontend(db: AsyncSession = Depends(get_db)):
    """
    Endpoint otimizado para consumo do front-end.

    Retorna todos os modelos com nome da marca embutido, valor FIPE formatado
    em BRL e total de registros — pronto para popular dropdowns e listagens.
    O CORS está habilitado para qualquer origem por padrão (configurável via env).
    """
    repo = ModeloRepository(db)
    modelos = await repo.get_all_with_marca(limit=1000)

    items = [
        ModeloFrontendItem(
            id=m.id,
            nome_modelo=m.nome,
            marca=m.marca.nome_marca,
            valor_fipe=m.valor_fipe,
            valor_fipe_formatado=_format_currency_br(m.valor_fipe),
        )
        for m in modelos
    ]

    return ModelosFrontendResponse(total=len(items), modelos=items)


@router.get("/{modelo_id}", response_model=ModeloReadWithMarca, summary="Buscar modelo")
async def get_modelo(modelo_id: int, db: AsyncSession = Depends(get_db)):
    repo = ModeloRepository(db)
    modelo = await repo.get_with_marca(modelo_id)
    if not modelo:
        raise HTTPException(status_code=404, detail="Modelo não encontrado")
    return modelo


@router.post(
    "/",
    response_model=ModeloRead,
    status_code=status.HTTP_201_CREATED,
    summary="Criar modelo",
)
async def create_modelo(
    data: ModeloCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    """Cria um novo modelo. Requer autenticação."""
    marca_repo = MarcaRepository(db)
    if not await marca_repo.get(data.marca_id):
        raise HTTPException(status_code=404, detail="Marca não encontrada")
    repo = ModeloRepository(db)
    return await repo.create(data.model_dump())


@router.put("/{modelo_id}", response_model=ModeloRead, summary="Atualizar modelo")
async def update_modelo(
    modelo_id: int,
    data: ModeloUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    repo = ModeloRepository(db)
    modelo = await repo.get(modelo_id)
    if not modelo:
        raise HTTPException(status_code=404, detail="Modelo não encontrado")
    if data.marca_id:
        marca_repo = MarcaRepository(db)
        if not await marca_repo.get(data.marca_id):
            raise HTTPException(status_code=404, detail="Marca não encontrada")
    return await repo.update(modelo, data.model_dump(exclude_none=True))


@router.delete("/{modelo_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Deletar modelo")
async def delete_modelo(
    modelo_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    repo = ModeloRepository(db)
    modelo = await repo.delete(modelo_id)
    if not modelo:
        raise HTTPException(status_code=404, detail="Modelo não encontrado")
