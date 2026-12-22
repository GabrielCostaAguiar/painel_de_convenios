"""Catálogo de validação da Execução (SIAFI): estrutura, sem tocar no banco."""

from django.apps import apps

from apps.execucao.validacao.catalogo import PREFIXO, TABELAS, TESTES
from apps.execucao.validacao.limites import LIMITES_CONHECIDOS


def test_ids_unicos_e_campos_obrigatorios():
    ids = [t["id"] for t in TESTES]
    assert len(ids) == len(set(ids))
    for t in TESTES:
        assert t["severidade"] in ("ERRO", "ALERTA")
        assert t["tabela"] and t["descricao"]
        assert ("sql" in t) != ("funcao" in t), t["id"]


def test_toda_tabela_do_catalogo_e_um_model_siafi():
    tabelas_models = {
        m._meta.db_table
        for m in apps.get_app_config("execucao").get_models()
        if m._meta.db_table.startswith(PREFIXO)
    }
    assert set(TABELAS) == tabelas_models


def test_todo_limite_e_usado_por_um_teste():
    usados = {t["chave_limite"] for t in TESTES if "chave_limite" in t}
    assert usados == set(LIMITES_CONHECIDOS)
