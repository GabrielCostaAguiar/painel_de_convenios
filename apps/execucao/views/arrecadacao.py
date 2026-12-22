"""
Sub-aba Arrecadação (gold.vw_receita_arrecadada).
"""

from apps.execucao.services import get_arrecadacao_qs

from ._filtros import execucao_render, ler_filtros_execucao

COLUNAS = [
    "UO",
    "Tipo SIAFI",
    "Nº SIAFI",
    "Ano Exercício Receita",
    "Código Classificação Receita",
    "Tipo de Receita",
    "Fonte",
    "Receita Arrecadada (R$)",
    "Classificação Receita",
    "Data da Arrecadação",
]
CAMPOS = [
    "ds_uo",
    "ds_tipo_siafi",
    "nr_siafi",
    "nr_ano_exercicio",
    "cd_classificacao_receita_formatado",
    "ds_tipo_receita",
    "cd_fonte_recurso",
    "vl_arrecadado_liquido",
    "ds_classificacao_receita",
    "dt_arrecadacao",
]
LARGURAS = [320, 170, 100, 110, 150, 150, 70, 150, 380, 120]
NOME_EXPORT = "receita_arrecadada"


def consulta(request):
    """QuerySet filtrado da aba — compartilhado por tela e export."""
    return get_arrecadacao_qs(ler_filtros_execucao(request.GET))


def arrecadacao(request):
    return execucao_render(
        request,
        consulta(request),
        colunas=COLUNAS,
        campos=CAMPOS,
        titulo="Arrecadação",
        secao_sub="arrecadacao",
        larguras=LARGURAS,
    )
