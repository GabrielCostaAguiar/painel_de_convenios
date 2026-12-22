"""
Registro das fontes da Execução Estadual (SIAFI): cada fonte vira um `partial`
do loader genérico (core/carga/loader.py) e entra em `_LOADERS_EXECUCAO`.

A ordem de `_LOADERS_EXECUCAO` é a ordem de carga. Os models não têm ForeignKey
entre si, então a ordem não afeta a consistência.
"""

from functools import partial

from core.carga.loader import carregar_tabela_generica

from .models import (
    SiafiDespesa,
    SiafiDespesaRp,
    SiafiReceitaArrecadada,
    SiafiReceitaAnulada,
    SiafiReceitaBanco,
    SiafiReceitaReclassificada,
)

carregar_siafi_receita_arrecadada = partial(
    carregar_tabela_generica, "siafi_receita_arrecadada", SiafiReceitaArrecadada
)
carregar_siafi_receita_anulada = partial(
    carregar_tabela_generica, "siafi_receita_anulada", SiafiReceitaAnulada
)

carregar_siafi_receita_reclassificada = partial(
    carregar_tabela_generica, "siafi_receita_reclassificada", SiafiReceitaReclassificada
)

carregar_siafi_receita_banco = partial(
    carregar_tabela_generica, "siafi_receita_banco", SiafiReceitaBanco
)

carregar_siafi_despesa = partial(
    carregar_tabela_generica, "siafi_despesa", SiafiDespesa
)

carregar_siafi_despesa_rp = partial(
    carregar_tabela_generica, "siafi_despesa_rp", SiafiDespesaRp
)

_LOADERS_EXECUCAO = {
    "siafi_receita_arrecadada": carregar_siafi_receita_arrecadada,
    "siafi_receita_anulada": carregar_siafi_receita_anulada,
    "siafi_receita_reclassificada": carregar_siafi_receita_reclassificada,
    "siafi_receita_banco": carregar_siafi_receita_banco,
    "siafi_despesa": carregar_siafi_despesa,
    "siafi_despesa_rp": carregar_siafi_despesa_rp,
}

FONTES_EXECUCAO = tuple(_LOADERS_EXECUCAO)
