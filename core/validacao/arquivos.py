"""
Arquivos de entrada: existem em data/raw e estão atualizados?

Cada tabela do app (ex.: sigcon_*) tem um arquivo esperado em data/raw (campo `arquivo`
de FONTES). Arquivo ausente significa que a ingestão não tem o que ler: ERRO.
Arquivo antigo significa que o painel está mostrando um retrato velho: ALERTA.

O limite de idade é <APP>_RAW_MAX_DIAS (ex.: SIGCON_RAW_MAX_DIAS em
config/settings/base.py, padrão 7).
"""

from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings

from core.ingestion.sources import caminhos_existentes
from core.validacao.volumetria import tabelas_com_prefixo

MAX_DIAS_PADRAO = 7


def max_dias(prefixo):
    nome = prefixo.rstrip("_").upper() + "_RAW_MAX_DIAS"
    return getattr(settings, nome, MAX_DIAS_PADRAO)


def arquivos_esperados(prefixo):
    """{tabela: caminho do arquivo em data/raw} para cada tabela do app com fonte."""
    from core.ingestion.sources import FONTES

    raiz = Path(settings.DATA_DIR) / "raw"
    return {
        tabela: raiz / FONTES[tabela].arquivo
        for tabela in tabelas_com_prefixo(prefixo)
        if tabela in FONTES
    }


def teste_arquivos_ausentes(prefixo):
    """(qt, amostra): arquivos esperados que não existem."""
    ausentes = [
        {"fonte": tabela, "arquivo": str(caminho.relative_to(Path(settings.DATA_DIR)))}
        for tabela, caminho in arquivos_esperados(prefixo).items()
        if not caminhos_existentes(caminho)
    ]
    return len(ausentes), ausentes


def teste_arquivos_antigos(prefixo, agora=None):
    """(qt, amostra): arquivos presentes com mais de `max_dias(prefixo)` dias."""
    agora = agora or datetime.now()
    limite = agora - timedelta(days=max_dias(prefixo))
    antigos = []
    for tabela, padrao in arquivos_esperados(prefixo).items():
        for caminho in caminhos_existentes(padrao):  # vazio = ausência, é do outro teste
            modificado = datetime.fromtimestamp(caminho.stat().st_mtime)
            if modificado < limite:
                antigos.append(
                    {
                        "fonte": tabela,
                        "arquivo": caminho.name,
                        "modificado_em": modificado.date().isoformat(),
                        "dias": (agora - modificado).days,
                    }
                )
    return len(antigos), antigos


def _linhas_do_csv(caminho, sep, encoding):
    """Linhas de dados de um CSV (sem o cabeçalho). Linha 100% vazia (fisicamente vazia ou só
    com células vazias/"N/A", o rodapé do BusinessObjects) não conta: a silver a remove."""
    import csv

    with open(caminho, encoding=encoding, newline="") as f:
        leitor = csv.reader(f, delimiter=sep)
        next(leitor, None)
        return sum(1 for linha in leitor if any(c.strip() not in ("", "N/A") for c in linha))


def teste_raw_x_banco(prefixo):
    """
    (qt, amostra): arquivo de data/raw cujo número de linhas difere do que está no banco.

    A comparação é por arquivo quando a tabela tem `nm_arquivo_origem` (CSVs de
    período) e pelo total quando a fonte é um arquivo único. Arquivo que existe no
    raw e não tem nenhuma linha no banco aparece com `linhas_banco` = 0.
    """
    from django.apps import apps
    from django.db.models import Count

    from core.ingestion.sources import FONTES

    modelos = {m._meta.db_table: m for m in apps.get_models()}
    divergencias = []
    for tabela, padrao in arquivos_esperados(prefixo).items():
        modelo = modelos[tabela]
        opcoes = FONTES[tabela].opcoes_leitura or {}
        sep = opcoes.get("sep", ";")
        encoding = opcoes.get("encoding", "utf-8")
        arquivos = caminhos_existentes(padrao)
        por_arquivo = "nm_arquivo_origem" in {c.name for c in modelo._meta.concrete_fields}
        if por_arquivo:
            banco = dict(
                modelo.objects.values_list("nm_arquivo_origem")
                .annotate(n=Count("pk"))
                .values_list("nm_arquivo_origem", "n")
            )
            for caminho in arquivos:
                n_raw = _linhas_do_csv(caminho, sep, encoding)
                n_banco = banco.pop(caminho.name, 0)
                if n_raw != n_banco:
                    divergencias.append(
                        {"fonte": tabela, "arquivo": caminho.name,
                         "linhas_raw": n_raw, "linhas_banco": n_banco}
                    )
            for nome, n_banco in banco.items():  # no banco, sem arquivo no raw
                divergencias.append(
                    {"fonte": tabela, "arquivo": nome, "linhas_raw": None, "linhas_banco": n_banco}
                )
        else:
            n_raw = sum(_linhas_do_csv(c, sep, encoding) for c in arquivos)
            n_banco = modelo.objects.count()
            if n_raw != n_banco:
                divergencias.append(
                    {"fonte": tabela, "arquivo": padrao.name,
                     "linhas_raw": n_raw, "linhas_banco": n_banco}
                )
    return len(divergencias), divergencias
