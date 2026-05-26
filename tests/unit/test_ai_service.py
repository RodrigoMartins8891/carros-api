"""
Unit tests for ai_service — no database or external calls needed.
"""
import pytest
from unittest.mock import MagicMock

from app.models.models import Carro, Modelo, Marca, CombustivelEnum
from app.services import ai_service


def _make_carro(
    id: int = 1,
    ano: int = 2020,
    quilometragem: float = 50_000,
    valor_anuncio: float = 80_000,
    valor_fipe: float = 85_000,
    combustivel: CombustivelEnum = CombustivelEnum.FLEX,
    modelo_id: int = 1,
    marca_id: int = 1,
) -> Carro:
    marca = MagicMock(spec=Marca)
    marca.id = marca_id
    marca.nome_marca = "Toyota"

    modelo = MagicMock(spec=Modelo)
    modelo.id = modelo_id
    modelo.nome = "Corolla"
    modelo.valor_fipe = valor_fipe
    modelo.marca_id = marca_id
    modelo.marca = marca

    carro = MagicMock(spec=Carro)
    carro.id = id
    carro.ano = ano
    carro.quilometragem = quilometragem
    carro.valor_anuncio = valor_anuncio
    carro.combustivel = combustivel
    carro.num_portas = 4
    carro.cor = "Prata"
    carro.modelo_id = modelo_id
    carro.modelo = modelo
    return carro


class TestAnalyzePrice:
    def test_subavaliado(self):
        carro = _make_carro(valor_anuncio=70_000, valor_fipe=85_000)
        result = ai_service.analyze_price(carro)
        assert result.classificacao == "Subavaliado"
        assert result.variacao_percentual < -10

    def test_na_faixa(self):
        carro = _make_carro(valor_anuncio=85_000, valor_fipe=85_000)
        result = ai_service.analyze_price(carro)
        assert result.classificacao == "Na faixa FIPE"

    def test_superavaliado(self):
        carro = _make_carro(valor_anuncio=100_000, valor_fipe=85_000)
        result = ai_service.analyze_price(carro)
        assert result.classificacao == "Superavaliado"
        assert result.variacao_percentual > 10

    def test_returns_all_fields(self):
        carro = _make_carro()
        result = ai_service.analyze_price(carro)
        assert result.carro_id == carro.id
        assert result.valor_fipe > 0
        assert result.sugestao_preco > 0
        assert result.analise


class TestSimilarityScore:
    def test_same_model_high_score(self):
        ref = _make_carro(id=1, modelo_id=1)
        candidate = _make_carro(id=2, modelo_id=1)
        score = ai_service._similarity_score(ref, candidate)
        assert score >= 0.4

    def test_different_brand_lower_score(self):
        ref = _make_carro(id=1, modelo_id=1, marca_id=1)
        candidate = _make_carro(id=2, modelo_id=5, marca_id=2)
        # Different model AND brand → score should be <= 0.5 (only year+price bonuses apply)
        score = ai_service._similarity_score(ref, candidate)
        assert score <= 0.5

    def test_same_year_boosts_score(self):
        ref = _make_carro(id=1, ano=2020, modelo_id=1)
        same_year = _make_carro(id=2, ano=2020, modelo_id=1)
        diff_year = _make_carro(id=3, ano=2010, modelo_id=1)
        assert ai_service._similarity_score(ref, same_year) > ai_service._similarity_score(ref, diff_year)


class TestDescriptionTemplate:
    def test_generates_non_empty_description(self):
        carro = _make_carro()
        desc = ai_service._generate_description_template(carro)
        assert len(desc) > 50
        assert "Toyota" in desc
        assert "Corolla" in desc

    def test_low_km_message(self):
        carro = _make_carro(quilometragem=10_000)
        desc = ai_service._generate_description_template(carro)
        assert "zero" in desc.lower() or "baixa" in desc.lower() or "apenas" in desc.lower()
