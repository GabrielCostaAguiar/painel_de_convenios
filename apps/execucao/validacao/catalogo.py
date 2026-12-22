"""
Catálogo de testes de qualidade da Execução Estadual (SIAFI-MG).

A base é um ESPELHO do SIAFI: os testes só medem e registram; nada é corrigido. Cada
teste é um dict com `id`, `severidade` (ERRO bloqueia, ALERTA só registra), `tabela`,
`descricao` e `sql` (linhas que VIOLAM a regra) ou `funcao` (devolve (qt, amostra)).
`validar_execucao` roda tudo e grava em ResultadoValidacao
(tabela dq_resultado_validacao_execucao).

IDs `T-<letra><nn>` numerados por `_numerar`. As letras: A volumetria e arquivos, B grão,
C completude, D formato e chave, E datas, F valores, G ligações com o SIGCON, H gold,
I encoding. `siafi_despesa_rp` (restos a pagar) é outro fluxo, com colunas e valores
próprios: os testes dela estão em blocos separados dentro de cada letra.

  ERRO   = a regra é verdadeira para a fonte.
  ALERTA = exceção conhecida, regra informativa ou ainda não confirmada.
  limite = exceção conhecida medida (limites.py): ALERTA até o limite, ERRO acima.
"""

from functools import partial

from django.apps import apps

from apps.execucao.validacao.limites import LIMITES_CONHECIDOS as LIM
from core.tipos_siafi import carregar_tipos_siafi
from core.validacao.arquivos import (
    teste_arquivos_antigos,
    teste_arquivos_ausentes,
    teste_raw_x_banco,
)
from core.validacao.sql import (
    sql_formato,
    sql_nao_nulo,
    sql_unicidade,
)
from core.validacao.texto import teste_mojibake
from core.validacao.volumetria import teste_volumetria

PREFIXO = "siafi_"

ARRECADADA = "siafi_receita_arrecadada"
ANULADA = "siafi_receita_anulada"
RECLASSIFICADA = "siafi_receita_reclassificada"
BANCO = "siafi_receita_banco"
DESPESA = "siafi_despesa"
DESPESA_RP = "siafi_despesa_rp"

TABELAS = [ARRECADADA, ANULADA, RECLASSIFICADA, BANCO, DESPESA, DESPESA_RP]
# Tabelas cuja linha sempre tem convênio (nr_siafi, cd_uo): chave nula é defeito.
TABELAS_CHAVE_OBRIGATORIA = TABELAS
# Tabelas cujo siafi_uo usa o SIAFI sem zeros à esquerda (montar_siafi_uo_sem_zeros): todas.
TABELAS_SIAFI_UO_SEM_ZEROS = TABELAS


def _numerar(categoria, testes):
    """Atribui `T-<categoria><nn>` em sequência a cada teste da lista."""
    for i, teste in enumerate(testes, start=1):
        teste["id"] = f"T-{categoria}{i:02d}"
    return testes


def _limitado(teste, chave):
    """Marca o teste como 'exceção conhecida com limite' (ver limites.py)."""
    limite = LIM[chave]
    teste["severidade"] = "ERRO"
    teste["limite"] = limite
    teste["chave_limite"] = chave
    teste["descricao"] += f" [exceção conhecida: até {limite} em ALERTA, acima disso ERRO]"
    return teste


def _colunas(tabela):
    """Colunas do model (sem o id): o grão é a linha inteira, não há chave natural."""
    for modelo in apps.get_app_config("execucao").get_models():
        if modelo._meta.db_table == tabela:
            return [c.column for c in modelo._meta.concrete_fields if not c.primary_key]
    raise KeyError(tabela)


def _uniao_vazias(tabelas):
    return "\nUNION ALL\n".join(
        f"SELECT '{t}' AS tabela WHERE NOT EXISTS (SELECT 1 FROM {t})" for t in tabelas
    )


def _siafi_uo_esperado(tabela):
    """Linhas cujo siafi_uo não é (nr_siafi sem zeros à esquerda || cd_uo)."""
    return f"""
        SELECT id, nr_siafi, cd_uo, siafi_uo
        FROM {tabela}
        WHERE siafi_uo IS DISTINCT FROM (NULLIF(LTRIM(nr_siafi, '0'), '') || cd_uo)
    """


def _fora_do_sigcon(tabela):
    """Chaves siafi_uo (sem zeros) que não existem em sigcon_convenio: convênios que o
    SIGCON não tem (ou chave antiga). Compara em SQL, sem importar o app do SIGCON."""
    return f"""
        SELECT NULLIF(LTRIM(x.nr_siafi, '0'), '') || x.cd_uo AS siafi_uo, COUNT(*) AS linhas
        FROM {tabela} x
        WHERE x.nr_siafi IS NOT NULL AND x.cd_uo IS NOT NULL
          AND NOT EXISTS (
              SELECT 1 FROM sigcon_convenio s
              WHERE s.siafi_uo = NULLIF(LTRIM(x.nr_siafi, '0'), '') || x.cd_uo
          )
        GROUP BY 1
    """


def _tipos_siafi():
    return set(carregar_tipos_siafi())


# --- T-A: volumetria e arquivos de entrada -----------------------------------

TESTES_A = _numerar(
    "A",
    [
        {
            "severidade": "ERRO",
            "tabela": "siafi_*",
            "descricao": "Linhas do parquet (silver) iguais às da tabela no banco",
            "funcao": partial(teste_volumetria, PREFIXO),
        },
        {
            "severidade": "ERRO",
            "tabela": "siafi_*",
            "descricao": (
                "Linhas dos CSVs de data/raw iguais às do banco, arquivo por arquivo "
                "(linha fisicamente vazia do rodapé do BO não conta)"
            ),
            "funcao": partial(teste_raw_x_banco, PREFIXO),
        },
        {
            "severidade": "ERRO",
            "tabela": f"{len(TABELAS)} tabelas",
            "descricao": "Nenhuma tabela da Execução pode estar vazia",
            "sql": _uniao_vazias(TABELAS),
        },
        {
            "severidade": "ERRO",
            "tabela": DESPESA,
            "descricao": "A despesa do exercício não recebeu linhas do arquivo de restos a pagar (fluxo separado)",
            "sql": f"SELECT * FROM {DESPESA} WHERE nm_arquivo_origem = 'siafi_despesa_rp.csv'",
        },
        {
            "severidade": "ERRO",
            "tabela": "data/raw/siafi",
            "descricao": "Todo arquivo de entrada esperado existe em data/raw",
            "funcao": partial(teste_arquivos_ausentes, PREFIXO),
        },
        {
            "severidade": "ALERTA",
            "tabela": "data/raw/siafi",
            "descricao": "Arquivos de entrada com mais dias que SIAFI_RAW_MAX_DIAS desde a última modificação",
            "funcao": partial(teste_arquivos_antigos, PREFIXO),
        },
    ],
)

# --- T-B: grão ------------------------------------------------------------------
# Sem chave natural: a repetição de valores é legítima. O que não deveria existir é a
# linha INTEIRA repetida (inclui nm_arquivo_origem). Linha em branco não entra.

TESTES_B = _numerar(
    "B",
    [
        {
            "severidade": "ALERTA",
            "tabela": tabela,
            "descricao": f"Nenhuma linha repetida por inteiro em {tabela}",
            "sql": sql_unicidade(tabela, _colunas(tabela), filtro="nr_siafi IS NOT NULL"),
        }
        for tabela in TABELAS
    ],
)

# --- T-C: completude ------------------------------------------------------------

_VALORES_OBRIGATORIOS = {
    ARRECADADA: ["dt_arrecadacao", "nr_ano_exercicio", "vl_arrecadado_liquido"],
    BANCO: ["vl_arrecadado_liquido"],
    DESPESA: ["nr_empenho", "nr_ano_empenho", "dt_empenho", "vl_empenhado", "vl_liquidado", "vl_pago_orcamentario"],
    DESPESA_RP: ["nr_empenho_origem", "nr_ano_empenho_origem", "dt_empenho"],
}

TESTES_C = _numerar(
    "C",
    [
        {
            "severidade": "ERRO",
            "tabela": tabela,
            "descricao": f"nr_siafi e cd_uo preenchidos em {tabela} (sem convênio não há ligação)",
            "sql": f"SELECT * FROM {tabela} WHERE nr_siafi IS NULL OR cd_uo IS NULL",
        }
        for tabela in TABELAS_CHAVE_OBRIGATORIA
    ]
    + [
        {
            "severidade": "ERRO",
            "tabela": tabela,
            "descricao": f"{coluna} preenchido em {tabela}",
            "sql": sql_nao_nulo(tabela, coluna),
        }
        for tabela, colunas in _VALORES_OBRIGATORIOS.items()
        for coluna in colunas
    ],
)

# --- T-D: formato e chave -------------------------------------------------------

TESTES_D = _numerar(
    "D",
    [
        {
            "severidade": "ERRO",
            "tabela": tabela,
            "descricao": f"nr_siafi só com dígitos em {tabela} (código é texto, nunca número)",
            "sql": sql_formato(tabela, "nr_siafi", "^[0-9]+$"),
        }
        for tabela in TABELAS
    ]
    + [
        {
            "severidade": "ERRO",
            "tabela": tabela,
            "descricao": f"cd_uo com 4 dígitos em {tabela}",
            "sql": sql_formato(tabela, "cd_uo", "^[0-9]{4}$"),
        }
        for tabela in TABELAS
    ]
    + [
        {
            "severidade": "ERRO",
            "tabela": tabela,
            "descricao": (
                f"siafi_uo de {tabela} = nr_siafi sem zeros à esquerda + cd_uo "
                "(mesma chave do SIGCON)"
            ),
            "sql": _siafi_uo_esperado(tabela),
        }
        for tabela in TABELAS_SIAFI_UO_SEM_ZEROS
    ]
    + [
        {
            "severidade": "ALERTA",
            "tabela": tabela,
            "descricao": f"cd_tipo_siafi de {tabela} existe no mapa de Tipo SIAFI (com ou sem zero à esquerda)",
            "sql": f"""
                SELECT cd_tipo_siafi, COUNT(*) AS linhas
                FROM {tabela}
                WHERE cd_tipo_siafi IS NOT NULL
                  AND LTRIM(cd_tipo_siafi, '0') NOT IN ({", ".join(repr(c) for c in sorted(_tipos_siafi()))})
                GROUP BY cd_tipo_siafi
            """,
        }
        for tabela in TABELAS
    ]
    + [
        {
            "severidade": "ALERTA",
            "tabela": tabela,
            "descricao": f"nr_cnpj_cpf_credor de {tabela} com 14 (CPF) ou 18 (CNPJ) caracteres formatados",
            "sql": f"""
                SELECT * FROM {tabela}
                WHERE nr_cnpj_cpf_credor IS NOT NULL
                  AND LENGTH(nr_cnpj_cpf_credor) NOT IN (14, 18)
            """,
        }
        for tabela in (DESPESA, DESPESA_RP)
    ]
    + [
        {
            "severidade": "ALERTA",
            "tabela": DESPESA,
            "descricao": "cd_natureza_dea tem 8 dígitos ou é '0' (sem natureza de origem)",
            "sql": sql_formato(DESPESA, "cd_natureza_dea", "^([0-9]{8}|0)$"),
        },
        {
            "severidade": "ALERTA",
            "tabela": DESPESA_RP,
            "descricao": "cd_natureza_dea tem 8 dígitos",
            "sql": sql_formato(DESPESA_RP, "cd_natureza_dea", "^[0-9]{8}$"),
        },
    ],
)

# --- T-E: datas e anos ----------------------------------------------------------

_DATAS = {
    ARRECADADA: "dt_arrecadacao",
    DESPESA: "dt_empenho",
    DESPESA_RP: "dt_empenho",
}
_ANOS = {
    ARRECADADA: "nr_ano_exercicio",
    BANCO: "nr_ano_exercicio",
    DESPESA: "nr_ano_empenho",
    DESPESA_RP: "nr_ano_empenho_origem",
}

TESTES_E = _numerar(
    "E",
    [
        {
            "severidade": "ERRO",
            "tabela": tabela,
            "descricao": f"{coluna} de {tabela} não está no futuro",
            "sql": f"SELECT * FROM {tabela} WHERE {coluna} > CURRENT_DATE",
        }
        for tabela, coluna in _DATAS.items()
    ]
    + [
        {
            "severidade": "ALERTA",
            "tabela": tabela,
            "descricao": f"{coluna} de {tabela} entre 1990 e o ano corrente",
            "sql": f"""
                SELECT * FROM {tabela}
                WHERE {coluna} < 1990 OR {coluna} > EXTRACT(YEAR FROM CURRENT_DATE)
            """,
        }
        for tabela, coluna in _ANOS.items()
    ]
    + [
        _limitado(
            {
                "tabela": DESPESA,
                "descricao": "dt_empenho no mesmo ano de nr_ano_empenho (despesa do exercício)",
                "sql": f"""
                    SELECT id, nr_siafi, cd_uo, nr_empenho, nr_ano_empenho, dt_empenho
                    FROM {DESPESA}
                    WHERE EXTRACT(YEAR FROM dt_empenho) <> nr_ano_empenho
                """,
            },
            "despesa_data_fora_do_ano_empenho",
        ),
        _limitado(
            {
                "tabela": DESPESA_RP,
                "descricao": "dt_empenho no mesmo ano de nr_ano_empenho_origem (restos a pagar)",
                "sql": f"""
                    SELECT id, nr_siafi, cd_uo, nr_empenho_origem, nr_ano_empenho_origem, dt_empenho
                    FROM {DESPESA_RP}
                    WHERE EXTRACT(YEAR FROM dt_empenho) <> nr_ano_empenho_origem
                """,
            },
            "rp_data_fora_do_ano_origem",
        ),
    ],
)

# --- T-F: valores ---------------------------------------------------------------

_VALORES_RP = [
    "vl_retencao_processado", "vl_retencao_nao_processado", "vl_restabelecido_processado",
    "vl_restabelecido_nao_processado", "vl_pago_processado", "vl_pago_nao_processado",
    "vl_liquidado_retido", "vl_inscrito_processado", "vl_inscrito_nao_processado", "vl_liquidado",
    "vl_cancelado_processado", "vl_cancelado_nao_processado",
    "vl_anulacao_retencao_processado", "vl_anulacao_retencao_nao_processado",
    "vl_anulacao_pagto_nao_processado", "vl_anulacao_pagamento_processado",
]

TESTES_F = _numerar(
    "F",
    [
        {
            "severidade": "ALERTA",
            "tabela": DESPESA,
            "descricao": "Valores empenhado, liquidado e pago orçamentário da despesa não são negativos",
            "sql": f"""
                SELECT * FROM {DESPESA}
                WHERE vl_empenhado < 0 OR vl_liquidado < 0 OR vl_pago_orcamentario < 0
            """,
        },
        {
            "severidade": "ALERTA",
            "tabela": DESPESA,
            "descricao": "Despesa: liquidado <= empenhado e pago <= liquidado",
            "sql": f"""
                SELECT * FROM {DESPESA}
                WHERE vl_liquidado > vl_empenhado + 0.01
                   OR vl_pago_orcamentario > vl_liquidado + 0.01
            """,
        },
        {
            "severidade": "ALERTA",
            "tabela": DESPESA_RP,
            "descricao": "Valores de restos a pagar não são negativos",
            "sql": f"""
                SELECT * FROM {DESPESA_RP}
                WHERE {" OR ".join(f"{c} < 0" for c in _VALORES_RP)}
            """,
        },
        _limitado(
            {
                "tabela": DESPESA_RP,
                "descricao": "Restos a pagar: vl_pago_nao_processado <= vl_inscrito_nao_processado",
                "sql": f"""
                    SELECT id, nr_siafi, cd_uo, nr_empenho_origem, nr_ano_empenho_origem,
                           vl_inscrito_nao_processado, vl_pago_nao_processado
                    FROM {DESPESA_RP}
                    WHERE vl_pago_nao_processado > vl_inscrito_nao_processado + 0.01
                """,
            },
            "rp_pago_maior_que_inscrito",
        ),
        {
            "severidade": "ALERTA",
            "tabela": BANCO,
            "descricao": "Soma de vl_arrecadado_liquido por convênio fecha entre siafi_receita_banco e siafi_receita_arrecadada",
            "sql": f"""
                WITH a AS (
                    SELECT nr_siafi, cd_uo, SUM(vl_arrecadado_liquido) AS vl
                    FROM {ARRECADADA} GROUP BY nr_siafi, cd_uo
                ), b AS (
                    SELECT nr_siafi, cd_uo, SUM(vl_arrecadado_liquido) AS vl
                    FROM {BANCO} GROUP BY nr_siafi, cd_uo
                )
                SELECT COALESCE(a.nr_siafi, b.nr_siafi) AS nr_siafi,
                       COALESCE(a.cd_uo, b.cd_uo) AS cd_uo,
                       a.vl AS vl_arrecadada, b.vl AS vl_banco
                FROM a FULL JOIN b ON a.nr_siafi = b.nr_siafi AND a.cd_uo = b.cd_uo
                WHERE ABS(COALESCE(a.vl, 0) - COALESCE(b.vl, 0)) > 0.01
            """,
        },
    ],
)

# --- T-G: ligações com o SIGCON ---------------------------------------------------
# Só informam: o painel liga SIAFI e SIGCON na gold; chave sem convênio no SIGCON é
# dado da fonte (convênio fora do SIGCON ou chave antiga), não se corrige aqui.

TESTES_G = _numerar(
    "G",
    [
        {
            "severidade": "ALERTA",
            "tabela": tabela,
            "descricao": f"siafi_uo de {tabela} existe em sigcon_convenio (informativo)",
            "sql": _fora_do_sigcon(tabela),
        }
        for tabela in TABELAS_SIAFI_UO_SEM_ZEROS
    ],
)

# --- T-H: gold ----------------------------------------------------------------------

TESTES_H = _numerar(
    "H",
    [
        {
            "severidade": "ERRO",
            "tabela": "gold.vw_receita_arrecadada",
            "descricao": "A gold não perde nem duplica linha: linhas = siafi_receita_arrecadada e ids únicos",
            "sql": f"""
                SELECT g.linhas, g.ids, (SELECT COUNT(*) FROM {ARRECADADA}) AS linhas_fonte
                FROM (
                    SELECT COUNT(*) AS linhas, COUNT(DISTINCT id) AS ids
                    FROM gold.vw_receita_arrecadada
                ) g
                WHERE g.linhas <> g.ids OR g.linhas <> (SELECT COUNT(*) FROM {ARRECADADA})
            """,
        },
        {
            "severidade": "ERRO",
            "tabela": "gold.vw_receita_arrecadada",
            "descricao": "A gold não traz linha em branco: nenhuma linha sem siafi_uo",
            "sql": "SELECT * FROM gold.vw_receita_arrecadada WHERE siafi_uo IS NULL",
        },
    ],
)

# --- T-I: encoding --------------------------------------------------------------------

TESTES_I = _numerar(
    "I",
    [
        {
            "severidade": "ALERTA",
            "tabela": "siafi_*",
            "descricao": "Sem mojibake (UTF-8 lido como cp1252, ex.: 'Ã§', 'Ã£', 'Â', 'â€') em colunas de texto",
            "funcao": partial(teste_mojibake, PREFIXO),
        },
    ],
)

TESTES = TESTES_A + TESTES_B + TESTES_C + TESTES_D + TESTES_E + TESTES_F + TESTES_G + TESTES_H + TESTES_I
