"""
Views de export CSV/XLSX das abas da Execução Estadual.

Cada export usa a mesma consulta, as mesmas colunas e os mesmos campos da tela
correspondente (módulo da sub-aba), para que o arquivo baixado tenha exatamente
as linhas — e na mesma ordem — que o usuário está vendo.

Atenção: core.web.exportacao não pode importar pandas/numpy (erro de OpenBLAS com
múltiplos workers em produção) — não introduza esse import neste caminho.
"""

from importlib import import_module

from ._filtros import execucao_exportar

# import_module, e não `from . import arrecadacao`: views/__init__.py reexporta a
# FUNÇÃO `arrecadacao`, que oculta o módulo de mesmo nome no pacote.
arrecadacao = import_module("apps.execucao.views.arrecadacao")


def _exportar(request, modulo, nome, formato):
    return execucao_exportar(modulo.consulta(request), modulo.COLUNAS, modulo.CAMPOS, nome, formato)


def arrecadacao_export_csv(request):
    return _exportar(request, arrecadacao, arrecadacao.NOME_EXPORT, "csv")


def arrecadacao_export_xlsx(request):
    return _exportar(request, arrecadacao, arrecadacao.NOME_EXPORT, "xlsx")
