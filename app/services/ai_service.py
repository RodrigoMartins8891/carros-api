"""
AI Service
==========
Provides intelligent features for the car catalog:

1. Automatic description generation
   - Uses Anthropic Claude API when ANTHROPIC_API_KEY is set
   - Falls back to a rule-based template engine otherwise

2. Price analysis / depreciation
   - Compares valor_anuncio vs valor_fipe
   - Classifies as subavaliado / na_faixa / superavaliado
   - Suggests an adjusted price

3. Similar vehicle recommendation
   - Calculates a similarity score based on model, brand, year, fuel, and price range
"""
from __future__ import annotations

import math
from typing import Optional, List

import httpx

from app.core.config import settings
from app.models.models import Carro, Modelo
from app.schemas.schemas import (
    AIDescricaoResponse,
    AIPrecoResponse,
    AIRecomendacaoItem,
    AIRecomendacaoResponse,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _format_currency(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ── Description Generation ────────────────────────────────────────────────────

async def _generate_description_ai(carro: Carro) -> str:
    """Calls Anthropic API to generate a sales description."""
    modelo: Modelo = carro.modelo
    marca_nome = modelo.marca.nome_marca
    prompt = (
        f"Gere uma descrição de venda atrativa e profissional para o seguinte veículo. "
        f"Use no máximo 3 parágrafos, destaque os pontos positivos e use linguagem persuasiva "
        f"voltada para compradores brasileiros.\n\n"
        f"Veículo:\n"
        f"- Marca: {marca_nome}\n"
        f"- Modelo: {modelo.nome}\n"
        f"- Ano: {carro.ano}\n"
        f"- Cor: {carro.cor}\n"
        f"- Combustível: {carro.combustivel.value}\n"
        f"- Número de portas: {carro.num_portas}\n"
        f"- Quilometragem: {carro.quilometragem:,.0f} km\n"
        f"- Valor de anúncio: {_format_currency(carro.valor_anuncio)}\n"
        f"- Valor FIPE: {_format_currency(modelo.valor_fipe)}\n"
    )

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 512,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["content"][0]["text"].strip()


def _generate_description_template(carro: Carro) -> str:
    """Rule-based description when AI API key is not configured."""
    modelo: Modelo = carro.modelo
    marca_nome = modelo.marca.nome_marca

    km = carro.quilometragem
    if km < 20_000:
        km_txt = f"apenas {km:,.0f} km rodados — praticamente zero!"
    elif km < 60_000:
        km_txt = f"{km:,.0f} km — quilometragem baixa para o ano."
    elif km < 120_000:
        km_txt = f"{km:,.0f} km rodados, bem conservado para a idade."
    else:
        km_txt = f"{km:,.0f} km — veículo rodado com histórico de manutenção."

    variacao = ((carro.valor_anuncio - modelo.valor_fipe) / modelo.valor_fipe) * 100
    if variacao <= -5:
        preco_txt = (
            f"Ótima oportunidade: anunciado por {_format_currency(carro.valor_anuncio)}, "
            f"abaixo da Tabela FIPE ({_format_currency(modelo.valor_fipe)})."
        )
    elif variacao <= 5:
        preco_txt = (
            f"Preço justo de {_format_currency(carro.valor_anuncio)}, "
            f"alinhado com a Tabela FIPE ({_format_currency(modelo.valor_fipe)})."
        )
    else:
        preco_txt = (
            f"Veículo anunciado por {_format_currency(carro.valor_anuncio)}. "
            f"Valor FIPE de referência: {_format_currency(modelo.valor_fipe)}."
        )

    return (
        f"Confira este incrível {marca_nome} {modelo.nome} {carro.ano}, na cor {carro.cor.lower()}, "
        f"movido a {carro.combustivel.value.lower()}, com {carro.num_portas} portas. "
        f"Com {km_txt}\n\n"
        f"{preco_txt} Não perca esta chance de adquirir um veículo de qualidade com procedência garantida.\n\n"
        f"Entre em contato agora e agende seu test drive!"
    )


async def generate_description(carro: Carro) -> AIDescricaoResponse:
    if settings.ANTHROPIC_API_KEY:
        try:
            descricao = await _generate_description_ai(carro)
        except Exception:
            descricao = _generate_description_template(carro)
    else:
        descricao = _generate_description_template(carro)

    return AIDescricaoResponse(carro_id=carro.id, descricao=descricao)


# ── Price Analysis ────────────────────────────────────────────────────────────

def analyze_price(carro: Carro) -> AIPrecoResponse:
    fipe = carro.modelo.valor_fipe
    anuncio = carro.valor_anuncio
    variacao = ((anuncio - fipe) / fipe) * 100

    # Age-based expected depreciation: ~10% per year after the first
    from datetime import datetime
    idade = max(0, datetime.now().year - carro.ano)
    depreciacao_esperada = min(0.6, idade * 0.08)  # cap at 60%
    valor_esperado = fipe * (1 - depreciacao_esperada)

    if variacao < -10:
        classificacao = "Subavaliado"
        analise = (
            f"O veículo está {abs(variacao):.1f}% abaixo da Tabela FIPE. "
            f"Excelente oportunidade para o comprador. Considere aumentar o preço."
        )
        sugestao = max(valor_esperado, anuncio * 1.05)
    elif variacao <= 10:
        classificacao = "Na faixa FIPE"
        analise = (
            f"Preço dentro da margem aceitável ({variacao:+.1f}% em relação à FIPE). "
            f"Veículo com {idade} ano(s) de uso, depreciação esperada de {depreciacao_esperada*100:.0f}%."
        )
        sugestao = anuncio
    else:
        classificacao = "Superavaliado"
        analise = (
            f"O veículo está {variacao:.1f}% acima da Tabela FIPE. "
            f"Isso pode dificultar a venda. Recomendamos revisar o preço para até {_format_currency(fipe * 1.05)}."
        )
        sugestao = min(fipe * 1.05, anuncio * 0.95)

    return AIPrecoResponse(
        carro_id=carro.id,
        valor_fipe=fipe,
        valor_anuncio=anuncio,
        variacao_percentual=round(variacao, 2),
        classificacao=classificacao,
        analise=analise,
        sugestao_preco=round(sugestao, 2),
    )


# ── Recommendations ───────────────────────────────────────────────────────────

def _similarity_score(ref: Carro, candidate: Carro) -> float:
    """
    Returns a similarity score [0, 1].
    Factors: same model (+0.4), same brand (+0.2),
             year proximity (+0.2), price proximity (+0.1),
             same fuel (+0.1).
    """
    score = 0.0

    if candidate.modelo_id == ref.modelo_id:
        score += 0.4
    elif candidate.modelo.marca_id == ref.modelo.marca_id:
        score += 0.2

    # Year proximity (max diff 10 years)
    year_diff = abs(candidate.ano - ref.ano)
    score += max(0.0, 0.2 * (1 - year_diff / 10))

    # Price proximity (max diff 50%)
    if ref.valor_anuncio > 0:
        price_diff = abs(candidate.valor_anuncio - ref.valor_anuncio) / ref.valor_anuncio
        score += max(0.0, 0.1 * (1 - price_diff / 0.5))

    # Same fuel
    if candidate.combustivel == ref.combustivel:
        score += 0.1

    return round(score, 3)


def _classify_similarity(score: float) -> str:
    if score >= 0.7:
        return "Alta"
    elif score >= 0.4:
        return "Média"
    return "Baixa"


def build_recommendations(
    ref: Carro,
    candidates: List[Carro],
    limite: int = 5,
) -> AIRecomendacaoResponse:
    scored = sorted(
        candidates,
        key=lambda c: _similarity_score(ref, c),
        reverse=True,
    )[:limite]

    items = [
        AIRecomendacaoItem(
            carro_id=c.id,
            modelo=c.modelo.nome,
            marca=c.modelo.marca.nome_marca,
            ano=c.ano,
            valor_anuncio=c.valor_anuncio,
            similaridade=_classify_similarity(_similarity_score(ref, c)),
        )
        for c in scored
    ]

    return AIRecomendacaoResponse(carro_referencia_id=ref.id, recomendacoes=items)
