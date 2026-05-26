from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Marca
from app.repositories.base import BaseRepository


class MarcaRepository(BaseRepository[Marca]):
    def __init__(self, db: AsyncSession):
        super().__init__(Marca, db)

    async def get_by_nome(self, nome_marca: str) -> Optional[Marca]:
        result = await self.db.execute(
            select(Marca).where(Marca.nome_marca == nome_marca)
        )
        return result.scalar_one_or_none()

    async def get_with_modelos(self, id: int) -> Optional[Marca]:
        result = await self.db.execute(
            select(Marca)
            .options(selectinload(Marca.modelos))
            .where(Marca.id == id)
        )
        return result.scalar_one_or_none()

    async def get_all_with_modelos(self) -> List[Marca]:
        result = await self.db.execute(
            select(Marca).options(selectinload(Marca.modelos)).order_by(Marca.nome_marca)
        )
        return list(result.scalars().all())
