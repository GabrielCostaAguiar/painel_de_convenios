"""
Views da Execução Estadual — um módulo por sub-aba, mais os exports.

O que urls.py referencia é reexportado aqui, então `views.<nome>` resolve
igual, independentemente de em qual módulo a função mora. A rota raiz da aba
(`execucao:execucao`) é a Arrecadação.
"""

from ._filtros import ler_filtros_execucao
from .arrecadacao import arrecadacao
from .em_construcao import VIEWS_EM_CONSTRUCAO
from .exports import arrecadacao_export_csv, arrecadacao_export_xlsx

execucao = arrecadacao  # raiz /execucao/ = primeira sub-aba

# Sub-abas sem dados: execucao_siafi, execucao_pcasp, credito_cota, ...
execucao_siafi = VIEWS_EM_CONSTRUCAO["execucao_siafi"]
execucao_pcasp = VIEWS_EM_CONSTRUCAO["execucao_pcasp"]
credito_cota = VIEWS_EM_CONSTRUCAO["credito_cota"]
controle_contrapartida = VIEWS_EM_CONSTRUCAO["controle_contrapartida"]
conta_bancaria_receita = VIEWS_EM_CONSTRUCAO["conta_bancaria_receita"]
saldo_conta_bancaria_pcasp = VIEWS_EM_CONSTRUCAO["saldo_conta_bancaria_pcasp"]
estimativa_receita = VIEWS_EM_CONSTRUCAO["estimativa_receita"]
portal_compras_siad = VIEWS_EM_CONSTRUCAO["portal_compras_siad"]

__all__ = [
    "execucao",
    "arrecadacao",
    "execucao_siafi",
    "execucao_pcasp",
    "credito_cota",
    "controle_contrapartida",
    "conta_bancaria_receita",
    "saldo_conta_bancaria_pcasp",
    "estimativa_receita",
    "portal_compras_siad",
    "arrecadacao_export_csv",
    "arrecadacao_export_xlsx",
    "ler_filtros_execucao",
]
