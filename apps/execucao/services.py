"""
Consultas das telas da Execução Estadual.

Mesmo desenho do apps/sigcon/services.py: cada aba tem um `get_*_qs(filtros)` que
parte da sua view gold, aplica os filtros e devolve o queryset ORDENADO. Nenhuma
ligação entre tabelas é feita aqui — vem pronta da gold (SQL).

As views não acessam o ORM direto: tela, export CSV e export XLSX chamam estas
funções, então o arquivo baixado sai com as mesmas linhas, na mesma ordem.

Filtros da Arrecadação ("" = sem filtro):
    ano, uo, nr_siafi, tipo_receita, classificacao, fonte

A tela sempre esconde as UOs não operacionais (fl_uo_excluida), como o QlikView
fazia. A gold mantém todas as linhas; o recorte é aqui, na consulta.
"""

from django.db import models

from core.web import Filtro, aplicar_filtros

from .models import GoldReceitaArrecadada

# Paginar sem order_by deixa o banco devolver ordens diferentes a cada página.
# Termina em "pk" porque o grão (lançamento) admite empate.
ORDENACAO_ARRECADACAO = ("-nr_ano_exercicio", "-dt_arrecadacao", "cd_uo", "pk")

SPEC_FILTROS = (
    Filtro("ano", "nr_ano_exercicio", "inteiro"),
    Filtro("uo", "cd_uo", texto=True, espaco=True),
    Filtro("nr_siafi", "nr_siafi", texto=True, espaco=True),
    Filtro("tipo_receita", "ds_tipo_receita"),
    Filtro("classificacao", "cd_classificacao_receita_formatado", texto=True, espaco=True),
    Filtro("fonte", "cd_fonte_recurso", texto=True, espaco=True),
)


def get_arrecadacao_qs(filtros: dict):
    """QuerySet[GoldReceitaArrecadada] filtrado para a aba Arrecadação."""
    qs = aplicar_filtros(GoldReceitaArrecadada.objects.filter(fl_uo_excluida=False), filtros, SPEC_FILTROS)
    return qs.order_by(*ORDENACAO_ARRECADACAO)


# ---------------------------------------------------------------------------
# Opções dos campos de filtro
# ---------------------------------------------------------------------------

def _distintos(qs, campo: str):
    qs = qs.exclude(**{f"{campo}__isnull": True})
    if not isinstance(qs.model._meta.get_field(campo), models.IntegerField):
        qs = qs.exclude(**{campo: ""})
    return list(qs.values_list(campo, flat=True).distinct().order_by(campo))


def get_opcoes_filtros() -> dict:
    """Listas que alimentam os campos de filtro (selects e datalists)."""
    base = GoldReceitaArrecadada.objects.all()
    return {
        "anos": sorted(_distintos(base, "nr_ano_exercicio"), reverse=True),
        "uos": _distintos(base, "cd_uo"),
        "siafis": _distintos(base, "nr_siafi"),
        "tipos_receita": _distintos(base, "ds_tipo_receita"),
        "classificacoes": _distintos(base, "cd_classificacao_receita_formatado"),
        "fontes": _distintos(base, "cd_fonte_recurso"),
    }
