from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Modelo, Marca
from app.repositories.base import BaseRepository


class ModeloRepository(BaseRepository[Modelo]):
    def __init__(self, db: AsyncSession):
        super().__init__(Modelo, db)

    async def get_with_marca(self, id: int) -> Optional[Modelo]:
        result = await self.db.execute(
            select(Modelo)
            .options(selectinload(Modelo.marca))
            .where(Modelo.id == id)
        )
        return result.scalar_one_or_none()

    async def get_by_marca(self, marca_id: int) -> List[Modelo]:
        result = await self.db.execute(
            select(Modelo)
            .options(selectinload(Modelo.marca))
            .where(Modelo.marca_id == marca_id)
            .order_by(Modelo.nome)
        )
        return list(result.scalars().all())

    async def get_all_with_marca(self, skip: int = 0, limit: int = 200) -> List[Modelo]:
        result = await self.db.execute(
            select(Modelo)
            .options(selectinload(Modelo.marca))
            .join(Modelo.marca)
            .order_by(Marca.nome_marca, Modelo.nome)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())
