from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import (
    String, Integer, Float, DateTime, ForeignKey,
    Text, Boolean, Enum as SAEnum
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
import enum


class CombustivelEnum(str, enum.Enum):
    GASOLINA = "Gasolina"
    ETANOL = "Etanol"
    FLEX = "Flex"
    DIESEL = "Diesel"
    ELETRICO = "Elétrico"
    HIBRIDO = "Híbrido"
    GNV = "GNV"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )


class Marca(Base):
    __tablename__ = "marcas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nome_marca: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)

    modelos: Mapped[List["Modelo"]] = relationship(
        "Modelo", back_populates="marca", cascade="all, delete-orphan"
    )


class Modelo(Base):
    __tablename__ = "modelos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    marca_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("marcas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    valor_fipe: Mapped[float] = mapped_column(Float, nullable=False)

    marca: Mapped["Marca"] = relationship("Marca", back_populates="modelos")
    carros: Mapped[List["Carro"]] = relationship(
        "Carro", back_populates="modelo", cascade="all, delete-orphan"
    )


class Carro(Base):
    __tablename__ = "carros"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    modelo_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("modelos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    timestamp_cadastro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    combustivel: Mapped[CombustivelEnum] = mapped_column(
        SAEnum(CombustivelEnum), nullable=False
    )
    num_portas: Mapped[int] = mapped_column(Integer, nullable=False)
    cor: Mapped[str] = mapped_column(String(50), nullable=False)
    quilometragem: Mapped[float] = mapped_column(Float, nullable=False)
    valor_anuncio: Mapped[float] = mapped_column(Float, nullable=False)
    descricao: Mapped[Optional[str]] = mapped_column(Text)

    modelo: Mapped["Modelo"] = relationship("Modelo", back_populates="carros")
