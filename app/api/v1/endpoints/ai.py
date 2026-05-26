from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.carro_repository import CarroRepository
from app.schemas.schemas import (
    AIDescricaoRequest,
    AIDescricaoResponse,
    AIPrecoRequest,
    AIPrecoResponse,
    AIRecomendacaoRequest,
    AIRecomendacaoResponse,
)
from app.services import ai_service

router = APIRouter()


@router.post(
    "/descricao",
    response_model=AIDescricaoResponse,
    summary="Gerar descrição automática",
)
async def gerar_descricao(
    body: AIDescricaoRequest,
    salvar: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """
    Gera uma descrição de venda para o veículo usando IA (Anthropic Claude)
    quando a variável `ANTHROPIC_API_KEY` estiver configurada.
    Caso contrário, usa um gerador de templates baseado em regras.

    Se `salvar=true`, persiste a descrição gerada no registro do carro.
    """
    repo = CarroRepository(db)
    carro = await repo.get_full(body.carro_id)
    if not carro:
        raise HTTPException(status_code=404, detail="Carro não encontrado")

    result = await ai_service.generate_description(carro)

    if salvar:
        await repo.update(carro, {"descricao": result.descricao})
        result.saved = True

    return result


@router.post(
    "/analise-preco",
    response_model=AIPrecoResponse,
    summary="Análise de preço vs FIPE",
)
async def analisar_preco(
    body: AIPrecoRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Analisa o valor de anúncio em relação à Tabela FIPE e à
    depreciação esperada pelo ano do veículo.

    Retorna:
    - Variação percentual em relação à FIPE
    - Classificação: Subavaliado / Na faixa FIPE / Superavaliado
    - Sugestão de preço ajustado
    """
    repo = CarroRepository(db)
    carro = await repo.get_full(body.carro_id)
    if not carro:
        raise HTTPException(status_code=404, detail="Carro não encontrado")

    return ai_service.analyze_price(carro)


@router.post(
    "/recomendacoes",
    response_model=AIRecomendacaoResponse,
    summary="Recomendação de veículos similares",
)
async def recomendar_similares(
    body: AIRecomendacaoRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Recomenda veículos similares ao informado com base em:
    - Mesmo modelo (peso alto)
    - Mesma marca
    - Proximidade de ano
    - Proximidade de preço
    - Mesmo combustível

    Retorna os N veículos mais similares com um score de similaridade.
    """
    repo = CarroRepository(db)
    carro = await repo.get_full(body.carro_id)
    if not carro:
        raise HTTPException(status_code=404, detail="Carro não encontrado")

    candidates = await repo.get_similares(carro, exclude_id=body.carro_id, limite=body.limite * 2)
    return ai_service.build_recommendations(carro, candidates, limite=body.limite)
