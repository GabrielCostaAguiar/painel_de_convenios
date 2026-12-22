"""
Management command: carregar_execucao

Full refresh das tabelas da Execução Estadual (SIAFI) a partir dos Parquets Silver.

Carga avulsa: não é chamado pelo `rodar_pipeline`.

Pré-requisito por fonte:
    python manage.py rodar_ingestao <fonte>
    python manage.py rodar_silver <fonte>

Uso:
    python manage.py carregar_execucao
    python manage.py carregar_execucao --fonte siafi_receita_arrecadada
"""

from apps.execucao.loader import _LOADERS_EXECUCAO
from core.carga.comando import ComandoCarga


class Command(ComandoCarga):
    help = (
        "Full refresh das tabelas da Execução Estadual (SIAFI) a partir dos Parquets Silver. "
        "Sem argumentos, carrega todas; use --fonte para escolher."
    )
    rotulo = "EXECUÇÃO"
    loaders = _LOADERS_EXECUCAO
