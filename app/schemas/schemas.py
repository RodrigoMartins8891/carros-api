from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr, field_validator

from app.models.models import CombustivelEnum


# ── Marca ────────────────────────────────────────────────────────────────────

class MarcaBase(BaseModel):
    nome_marca: str = Field(..., min_length=1, max_length=100, examples=["Toyota"])


class MarcaCreate(MarcaBase):
    pass


class MarcaUpdate(BaseModel):
    nome_marca: Optional[str] = Field(None, min_length=1, max_length=100)


class MarcaRead(MarcaBase):
    id: int

    model_config = {"from_attributes": True}


class MarcaReadWithModelos(MarcaRead):
    modelos: List["ModeloRead"] = []


# ── Modelo ───────────────────────────────────────────────────────────────────

class ModeloBase(BaseModel):
    nome: str = Field(..., min_length=1, max_length=150, examples=["Corolla"])
    valor_fipe: float = Field(..., gt=0, examples=[89000.00])
    marca_id: int = Field(..., gt=0)


class ModeloCreate(ModeloBase):
    pass


class ModeloUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=1, max_length=150)
    valor_fipe: Optional[float] = Field(None, gt=0)
    marca_id: Optional[int] = Field(None, gt=0)


class ModeloRead(ModeloBase):
    id: int

    model_config = {"from_attributes": True}


class ModeloReadWithMarca(ModeloRead):
    marca: MarcaRead


# Frontend-optimized listing response
class ModeloFrontendItem(BaseModel):
    id: int
    nome_modelo: str
    marca: str
    valor_fipe: float
    valor_fipe_formatado: str

    model_config = {"from_attributes": True}


class ModelosFrontendResponse(BaseModel):
    total: int
    modelos: List[ModeloFrontendItem]


# ── Carro ────────────────────────────────────────────────────────────────────

class CarroBase(BaseModel):
    modelo_id: int = Field(..., gt=0)
    ano: int = Field(..., ge=1900, le=2100, examples=[2022])
    combustivel: CombustivelEnum = Field(..., examples=[CombustivelEnum.FLEX])
    num_portas: int = Field(..., ge=2, le=6, examples=[4])
    cor: str = Field(..., min_length=2, max_length=50, examples=["Prata"])
    quilometragem: float = Field(..., ge=0, examples=[45000.0])
    valor_anuncio: float = Field(..., gt=0, examples=[85000.00])
    descricao: Optional[str] = Field(None, max_length=2000)


class CarroCreate(CarroBase):
    pass


class CarroUpdate(BaseModel):
    modelo_id: Optional[int] = Field(None, gt=0)
    ano: Optional[int] = Field(None, ge=1900, le=2100)
    combustivel: Optional[CombustivelEnum] = None
    num_portas: Optional[int] = Field(None, ge=2, le=6)
    cor: Optional[str] = Field(None, min_length=2, max_length=50)
    quilometragem: Optional[float] = Field(None, ge=0)
    valor_anuncio: Optional[float] = Field(None, gt=0)
    descricao: Optional[str] = Field(None, max_length=2000)


class CarroRead(CarroBase):
    id: int
    timestamp_cadastro: datetime

    model_config = {"from_attributes": True}


class CarroReadFull(CarroRead):
    modelo: ModeloReadWithMarca


# ── Auth / User ──────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None


class UserRead(BaseModel):
    id: int
    email: str
    full_name: Optional[str]
    is_active: bool
    is_superuser: bool

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    email: Optional[str] = None


# ── AI ───────────────────────────────────────────────────────────────────────

class AIDescricaoRequest(BaseModel):
    carro_id: int


class AIDescricaoResponse(BaseModel):
    carro_id: int
    descricao: str
    saved: bool = False


class AIPrecoRequest(BaseModel):
    carro_id: int


class AIPrecoResponse(BaseModel):
    carro_id: int
    valor_fipe: float
    valor_anuncio: float
    variacao_percentual: float
    classificacao: str
    analise: str
    sugestao_preco: float


class AIRecomendacaoRequest(BaseModel):
    carro_id: int
    limite: int = Field(default=5, ge=1, le=20)


class AIRecomendacaoItem(BaseModel):
    carro_id: int
    modelo: str
    marca: str
    ano: int
    valor_anuncio: float
    similaridade: str


class AIRecomendacaoResponse(BaseModel):
    carro_referencia_id: int
    recomendacoes: List[AIRecomendacaoItem]


# ── Pagination ───────────────────────────────────────────────────────────────

class PaginatedCarros(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[CarroReadFull]


# Update forward refs
MarcaReadWithModelos.model_rebuild()
