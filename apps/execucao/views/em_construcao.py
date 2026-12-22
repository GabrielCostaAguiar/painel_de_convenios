"""
Sub-abas da Execução Estadual ainda sem fonte ingerida nem gold.

Cada uma mostra o cabeçalho e as sub-abas da seção, com "Em desenvolvimento".
Quando uma delas ganhar dados, troque a entrada por um módulo próprio (modelo:
arrecadacao.py) e crie as rotas de export.
"""

from ._filtros import execucao_em_construcao
from ._subabas import SUBABAS


def _fabrica(chave, titulo):
    def view(request):
        return execucao_em_construcao(request, titulo, chave)

    view.__name__ = chave
    return view


# execucao_siafi, execucao_pcasp, credito_cota, ... (todas menos a Arrecadação)
VIEWS_EM_CONSTRUCAO = {
    chave: _fabrica(chave, rotulo) for chave, rotulo, _ in SUBABAS if chave != "arrecadacao"
}
