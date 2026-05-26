from typing import Optional, List
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Carro, Modelo, Marca
from app.repositories.base import BaseRepository


class CarroRepository(BaseRepository[Carro]):
    def __init__(self, db: AsyncSession):
        super().__init__(Carro, db)

    async def get_full(self, id: int) -> Optional[Carro]:
        result = await self.db.execute(
            select(Carro)
            .options(
                selectinload(Carro.modelo).selectinload(Modelo.marca)
            )
            .where(Carro.id == id)
        )
        return result.scalar_one_or_none()

    async def get_multi_full(self, skip: int = 0, limit: int = 20) -> List[Carro]:
        result = await self.db.execute(
            select(Carro)
            .options(
                selectinload(Carro.modelo).selectinload(Modelo.marca)
            )
            .order_by(Carro.timestamp_cadastro.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_modelo(self, modelo_id: int) -> List[Carro]:
        result = await self.db.execute(
            select(Carro)
            .options(selectinload(Carro.modelo).selectinload(Modelo.marca))
            .where(Carro.modelo_id == modelo_id)
            .order_by(Carro.timestamp_cadastro.desc())
        )
        return list(result.scalars().all())

    async def get_similares(
        self,
        carro: Carro,
        exclude_id: int,
        limite: int = 5,
    ) -> List[Carro]:
        """Returns cars from the same model, or same brand, excluding carro itself."""
        # First try: same model
        result = await self.db.execute(
            select(Carro)
            .options(selectinload(Carro.modelo).selectinload(Modelo.marca))
            .where(and_(Carro.modelo_id == carro.modelo_id, Carro.id != exclude_id))
            .limit(limite)
        )
        similares = list(result.scalars().all())

        if len(similares) < limite:
            # Fill with same brand
            result2 = await self.db.execute(
                select(Carro)
                .options(selectinload(Carro.modelo).selectinload(Modelo.marca))
                .join(Carro.modelo)
                .where(
                    and_(
                        Modelo.marca_id == carro.modelo.marca_id,
                        Carro.id != exclude_id,
                        Carro.modelo_id != carro.modelo_id,
                    )
                )
                .limit(limite - len(similares))
            )
            extra = list(result2.scalars().all())
            similares.extend(extra)

        return similares[:limite]
