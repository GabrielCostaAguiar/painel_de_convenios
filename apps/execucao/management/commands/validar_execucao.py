"""
Management command: validar_execucao

Roda o catálogo de testes de qualidade da Execução Estadual (SIAFI)
(apps/execucao/validacao/catalogo.py) e grava cada resultado em ResultadoValidacao
(tabela dq_resultado_validacao_execucao), todos com o mesmo UUID de execução. A
mecânica comum está em core.validacao.executor.

A base é um espelho do SIAFI: o comando só mede e registra, nunca corrige. Falha de
teste ERRO faz o comando sair com código != 0; falha de ALERTA só é registrada. Testes
com `limite` (apps/execucao/validacao/limites.py) gravam ALERTA até o limite e ERRO acima.

Uso:
    python manage.py validar_execucao
"""

from apps.execucao.models import ResultadoValidacao
from apps.execucao.validacao.catalogo import TESTES
from core.validacao.executor import ComandoValidacao


class Command(ComandoValidacao):
    help = "Roda o catálogo de testes de qualidade da Execução Estadual (SIAFI) e registra o resultado."

    def obter_testes(self):
        return TESTES

    def modelo_resultado(self):
        return ResultadoValidacao
