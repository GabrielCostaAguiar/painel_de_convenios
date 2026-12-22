"""
Registro declarativo de todas as fontes de dados do projeto.

Para adicionar uma nova fonte:
  1. Crie uma instância de FonteDados com nome, arquivo, formato e opcoes_leitura.
  2. Adicione-a ao dicionário FONTES com a chave sendo o identificador da fonte.
  3. Coloque o arquivo (CSV ou Excel) em data/raw/<arquivo> antes de rodar a ingestão.

Não importe Django aqui — este módulo é carregado antes do setup do Django
em alguns contextos (ex.: testes unitários puros).

Estrutura de data/raw/:
  sigcon/   — exportações Business Objects / PRODEMGE do SIGCON-MG
  execucao/ — exportações QlikView de despesas estaduais
  uniao/    — dados abertos Transferegov (baixar_siconv.py → siconv.zip)
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FonteDados:
    nome: str        # identificador único; usado como chave em FONTES e como nome de pasta em bronze/
    arquivo: str     # caminho relativo a data/raw/ (pode incluir subpasta, ex.: "sigcon/sigcon_convenio.csv")
    formato: str     # "csv" ou "excel"
    descricao: str   # texto livre para documentação
    opcoes_leitura: dict = field(default_factory=dict)  # kwargs extras repassados a pd.read_csv / pd.read_excel


def caminhos_existentes(caminho) -> list:
    """
    Arquivos que existem para um caminho de fonte. O último componente pode ter
    curinga ('*'): devolve todos os que casam, em ordem alfabética. Sem curinga:
    [caminho] se for arquivo, senão []. Lista vazia = arquivo ausente.
    """
    from pathlib import Path

    caminho = Path(caminho)
    if "*" in caminho.name:
        return sorted(p for p in caminho.parent.glob(caminho.name) if p.is_file())
    return [caminho] if caminho.exists() else []


# ---------------------------------------------------------------------------
# Registro central de fontes
# Cada entrada aqui habilita: leitura, ingestão Bronze e comando de gerência.
# ---------------------------------------------------------------------------
# Opções de leitura comuns aos CSVs do SIGCON (export BusinessObjects).
_CSV_SIGCON = {"sep": ";", "encoding": "utf-8-sig"}

FONTES: dict[str, FonteDados] = {

    # -----------------------------------------------------------------------
    # SIGCON-MG — exportações Business Objects / PRODEMGE
    # Arquivos em: data/raw/sigcon/
    # Todos são CSV: sep=";", todos os campos entre aspas, UTF-8, nome do arquivo
    # == chave da fonte.
    # O cabeçalho é a 1ª linha do arquivo (header=0, default do pandas).
    #
    # Nomenclatura (Modelo de Extração das Bases Legadas v1.0): as chaves
    # abaixo substituem as antigas dcgce_*; caminho e opcoes_leitura ficam os
    # mesmos, exceto onde indicado.
    # -----------------------------------------------------------------------

    # ---- Tabelas a manter (alimentam o painel Consultas SIGCON) ----

    "sigcon_convenio": FonteDados(
        nome="sigcon_convenio",
        arquivo="sigcon/sigcon_convenio.csv",
        formato="csv",
        descricao="Convênios do SIGCON-MG — chave SIAFI+UO, valores e datas de vigência",
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_convenio_geral": FonteDados(
        nome="sigcon_convenio_geral",
        arquivo="sigcon/sigcon_convenio_geral.csv",
        formato="csv",
        descricao=(
            "Dados gerais do SIGCON-MG — traz data de publicação, assinatura e "
            "código do plano de trabalho. Fundido em Convenio no ETL."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_plano_trabalho": FonteDados(
        nome="sigcon_plano_trabalho",
        arquivo="sigcon/sigcon_plano_trabalho.csv",
        formato="csv",
        descricao=(
            "Planos de trabalho — PK: plano_trabalho_codigo. Traz título, objeto, "
            "razão social e CNPJ do concedente, CNPJ do proponente."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_cronograma_desembolso": FonteDados(
        nome="sigcon_cronograma_desembolso",
        arquivo="sigcon/sigcon_cronograma_desembolso.csv",
        formato="csv",
        descricao=(
            "Cronograma de desembolsos — liga-se ao convênio via plano_trabalho_codigo. "
            "SIAFI+UO são carimbados no ETL via Geral+CodigoConvenio."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_plano_aplicacao": FonteDados(
        nome="sigcon_plano_aplicacao",
        arquivo="sigcon/sigcon_plano_aplicacao.csv",
        formato="csv",
        descricao="Planos de aplicação — liga-se ao convênio via codigo_plano_trabalho",
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_termo_aditivo": FonteDados(
        nome="sigcon_termo_aditivo",
        arquivo="sigcon/sigcon_termo_aditivo.csv",
        formato="csv",
        descricao=(
            "Termos aditivos — PK: termo_aditivo_codigo_sequencial. "
            "SIAFI+UO carimbados via ponte sigcon_chave_termo_aditivo."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_prorrogacao_oficio": FonteDados(
        nome="sigcon_prorrogacao_oficio",
        arquivo="sigcon/sigcon_prorrogacao_oficio.csv",
        formato="csv",
        descricao=(
            "Prorrogações de ofício — prorrogacao_oficio_codigo_convenio é o "
            "código sequencial do convênio (não é SIAFI)."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_declaracao_contrapartida": FonteDados(
        nome="sigcon_declaracao_contrapartida",
        arquivo="sigcon/sigcon_declaracao_contrapartida.csv",
        formato="csv",
        descricao=(
            "Declarações de contrapartida — PK: declaracao_contrapartida_codigo. "
            "SIAFI+UO carimbados via ponte sigcon_chave_declaracao."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_unidade_executora": FonteDados(
        nome="sigcon_unidade_executora",
        arquivo="sigcon/sigcon_unidade_executora.csv",
        formato="csv",
        descricao=(
            "Unidades executoras — relação 1:N com o convênio (≈12 unidades por "
            "convênio em média), chave SIAFI+UO do convênio + unidade executora."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_nt_emenda": FonteDados(
        nome="sigcon_nt_emenda",
        arquivo="sigcon/sigcon_nt_emenda.csv",
        formato="csv",
        descricao="Notas técnicas de emendas parlamentares — liga via plano_trabalho_codigo+UO",
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_concedente": FonteDados(
        nome="sigcon_concedente",
        arquivo="sigcon/sigcon_concedente.csv",
        formato="csv",
        descricao="Dimensão de esferas — chave: concedente_cnpj → concedente_esfera",
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_tabela_uo": FonteDados(
        nome="sigcon_tabela_uo",
        arquivo="sigcon/sigcon_tabela_uo.csv",
        formato="csv",
        descricao="Tabela de unidades orçamentárias — chave: uo_codigo → uo_nome",
        opcoes_leitura=_CSV_SIGCON,
    ),

    # ---- Pontes ETL (carimbo de chaves; usadas só no loader, não geram aba no painel) ----

    "sigcon_chave_plano_trabalho": FonteDados(
        nome="sigcon_chave_plano_trabalho",
        arquivo="sigcon/sigcon_chave_plano_trabalho.csv",
        formato="csv",
        descricao=(
            "Ponte ETL: mapeia conveno_codigo_plano_trabalho → SIAFI+UO. "
            "Usada para derivar tipo de contrapartida por SIAFI_UO."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_chave_termo_aditivo": FonteDados(
        nome="sigcon_chave_termo_aditivo",
        arquivo="sigcon/sigcon_chave_termo_aditivo.csv",
        formato="csv",
        descricao=(
            "Ponte ETL: mapeia termo_aditivo_codigo_sequencial → SIAFI+UO+plano_trabalho_codigo"
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_chave_declaracao": FonteDados(
        nome="sigcon_chave_declaracao",
        arquivo="sigcon/sigcon_chave_declaracao.csv",
        formato="csv",
        descricao=(
            "Ponte ETL: mapeia declaracao_contrapartida_codigo → SIAFI+UO"
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),
    "sigcon_chave_convenio": FonteDados(
        nome="sigcon_chave_convenio",
        arquivo="sigcon/sigcon_chave_convenio.csv",
        formato="csv",
        descricao=(
            "Ponte ETL: mapeia convenio_codigo_sequencial → SIAFI+UO. "
            "Usada para enriquecer sigcon_convenio_geral (que não tem UO) e o cronograma."
        ),
        opcoes_leitura=_CSV_SIGCON,
    ),

    # -----------------------------------------------------------------------
    # Transferegov / SICONV — dados abertos do governo federal
    # Arquivos em: data/raw/uniao/   (baixar via baixar_siconv.py)
    # -----------------------------------------------------------------------

    "siconv_convenio": FonteDados(
        nome="siconv_convenio",
        arquivo="uniao/siconv_convenio.csv",
        formato="csv",
        descricao="Convênios Transferegov — dados abertos (SICONV/União)",
        # utf-8-sig (não latin-1): o export tem BOM UTF-8; lido como latin-1 o
        # BOM sobra como 3 bytes de lixo antes do nome da 1ª coluna.
        opcoes_leitura={"sep": ";", "encoding": "utf-8-sig"},
    ),

    # -----------------------------------------------------------------------
    # Controle interno DCGCE — arquivo avulso em data/raw/
    # -----------------------------------------------------------------------

    "controle_sei": FonteDados(
        nome="controle_sei",
        arquivo="Controle SEI.xlsx",
        formato="excel",
        descricao=(
            "Planilha de controle do nº SEI por convênio. "
            "Chave: Nº_SEI + Nº SIAFI_(SIGCON). "
            "usecols=range(27) exclui colunas duplicadas das posições 29-31 "
            "e os separadores Unnamed:27/28."
        ),
        opcoes_leitura={"header": 0, "sheet_name": "Página1", "usecols": list(range(27))},
    ),

    # -----------------------------------------------------------------------
    # De-paras e tabelas de dimensão — arquivos avulsos em data/raw/
    # Usados na etapa de relacionamento R2+ (não geram aba no painel diretamente)
    # -----------------------------------------------------------------------

    "depara_siafi": FonteDados(
        nome="depara_siafi",
        arquivo="SIAFI2.csv",
        formato="csv",
        descricao=(
            "De-para de números SIAFI: mapeia (SIAFI2, UO2) → SIAFIATUAL+UOATUAL. "
            "Usado para projetar convênios na UO atual. "
            "Colunas: SIAFI1;UO1;SIAFI2;UO2;SIAFIATUAL;UOATUAL. "
            "Chave de join com sigcon_chaves: SIAFI_UO = SIAFI2 & UO2 (sem separador)."
        ),
        opcoes_leitura={"sep": ";", "encoding": "latin-1"},
    ),
    "depara_parlamentar": FonteDados(
        nome="depara_parlamentar",
        arquivo="De para nomes parlamentares.xlsx",
        formato="excel",
        descricao=(
            "De-para de nomes de parlamentares (Mapa_Nomes_Parlamentares do QlikView). "
            "Normaliza variações de grafia para um nome canônico."
        ),
        opcoes_leitura={"header": 0},
    ),

    # -----------------------------------------------------------------------
    # Tabelas do GRP — arquivos avulsos em data/raw/grp/
    # -----------------------------------------------------------------------

    "grp_instrumento": FonteDados(
            nome="grp_instrumento",
            arquivo="grp/grp_instrumento.csv",
            formato="csv",
            descricao=(
                "Núcleo usado por todas as telas: identificação, situação, vigência, convenente e valores."
                "Todas as variáveis são 1:1 com o instrumento, então reuni-las não duplica linhas."
            ),
            opcoes_leitura={"sep": ",", "encoding": "UTF-8"},  # sep ',' (com todos os campos entre aspas): os campos de texto livre têm vírgulas e quebravam a leitura; exportado com aspas, a ',' dentro do texto fica protegida e não vira coluna extra.
        ),
    "grp_prestacao_contas": FonteDados(
            nome="grp_prestacao_contas",
            arquivo="grp/grp_prestacao_contas.csv",
            formato="csv",
            descricao=(
                "Fase própria do ciclo de vida, vazia para instrumentos vigentes."
                "Alimenta um painel específico de prestação de contas."
                "Por ser 1:1, pode ser incorporada à consulta 01 sem risco, se preferir menos extrações."
           ),
           opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_planejamento_obras": FonteDados(
            nome="grp_planejamento_obras",
            arquivo="grp/grp_planejamento_obras.csv",
            formato="csv",
            descricao=(
                "Só se aplica a instrumentos de obras."
                "Separar evita 13 colunas quase sempre vazias no núcleo."
                "Também é 1:1 e pode ser incorporada à 01"
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_proposta_marco_logico": FonteDados(
            nome="grp_proposta_marco_logico",
            arquivo="grp/grp_proposta_marco_logico.csv",
            formato="csv",
            descricao=(
                "Textos longos do marco lógico: pesados, raramente filtrados e sujeitos a corte no Excel."
                "Deve permanecer separada também na silver (texto longo e pouco consultado é um motivo legítimo para uma tabela 1:1). Exportar em CSV."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_concedente": FonteDados(
            nome="grp_concedente",
            arquivo="grp/grp_concedente.csv",
            formato="csv",
            descricao=(
                "Origem da dimensão Concedente, cuja chave natural é o CNPJ"
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_emenda": FonteDados(
            nome="grp_emenda",
            arquivo="grp/grp_emenda.csv",
            formato="csv",
            descricao=(
                "Elo central da DCGCE com as emendas parlamentares. Permite painéis por parlamentar, ano e situação da emenda."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_interveniente": FonteDados(
            nome="grp_interveniente",
            arquivo="grp/grp_interveniente.csv",
            formato="csv",
            descricao=(
                "Identifica quem executa em nome do convenente, quando há interveniente (ver fl_interveniente_executor na 01)."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_unidade_executora": FonteDados(
            nome="grp_unidade_executora",
            arquivo="grp/grp_unidade_executora.csv",
            formato="csv",
            descricao=(
                "Responde à pergunta 'quais as unidades executoras?'. Os códigos de órgão devem apontar para a dimensão única de UO/órgão."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_municipio_atendido": FonteDados(
            nome="grp_municipio_atendido",
            arquivo="grp/grp_municipio_atendido.csv",
            formato="csv",
            descricao=(
                "Base para mapas e recortes territoriais. O código do município permite cruzar com IBGE."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_regiao_atendida": FonteDados(
            nome="grp_regiao_atendida",
            arquivo="grp/grp_regiao_atendida.csv",
            formato="csv",
            descricao=(
                "Recorte por região. Atenção: o grão inclui o município da região, então nunca juntar com a 09 sem agregar antes."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_recurso_concedente": FonteDados(
            nome="grp_recurso_concedente",
            arquivo="grp/grp_recurso_concedente.csv",
            formato="csv",
            descricao=(
                "Origem do recurso federal no orçamento estadual, por UO arrecadadora, com o órgão gestor."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_recurso_contrapartida": FonteDados(
            nome="grp_recurso_contrapartida",
            arquivo="grp/grp_recurso_contrapartida.csv",
            formato="csv",
            descricao=(
                "Contrapartida financeira do estado por UO financiadora."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_dotacao_contrapartida": FonteDados(
            nome="grp_dotacao_contrapartida",
            arquivo="grp/grp_dotacao_contrapartida.csv",
            formato="csv",
            descricao=(
                "Dotação orçamentária que suporta a contrapartida. Complementa a grp_recurso_contrapartida."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_acao_orcamentaria": FonteDados(
            nome="grp_acao_orcamentaria",
            arquivo="grp/grp_acao_orcamentaria.csv",
            formato="csv",
            descricao=(
                "Vínculo com o orçamento estadual. É a ponte natural com SIAFI/SIGCON (ação + UO)."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_instrumento_financiado": FonteDados(
            nome="grp_instrumento_financiado",
            arquivo="grp/grp_instrumento_financiado.csv",
            formato="csv",
            descricao=(
                "Responde à pergunta 'quais são os outros instrumentos financiados?'. Relaciona instrumentos entre si."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_item_executar": FonteDados(
            nome="grp_item_executar",
            arquivo="grp/grp_item_executar.csv",
            formato="csv",
            descricao=(
                "Detalhe da despesa prevista. Maior volume do modelo: exportar em CSV. A fonte não tem ID de item, por isso todos os atributos marcados G são obrigatórios."
            ),
            opcoes_leitura={"sep": ",", "encoding": "UTF-8"},  # sep ',' (com todos os campos entre aspas): os campos de texto livre têm vírgulas e quebravam a leitura; exportado com aspas, a ',' dentro do texto fica protegida e não vira coluna extra.
        ),
    "grp_cronograma_desembolso": FonteDados(
            nome="grp_cronograma_desembolso",
            arquivo="grp/grp_cronograma_desembolso.csv",
            formato="csv",
            descricao=(
                "Fluxo financeiro previsto. 'Mês Descritivo' e 'Mês Abreviado' foram excluídos porque derivam de 'Desembolso - Mês' e serão calculados em SQL."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_cronograma_fisico": FonteDados(
            nome="grp_cronograma_fisico",
            arquivo="grp/grp_cronograma_fisico.csv",
            formato="csv",
            descricao=(
                "Execução física planejada. Atenção: os dados da meta se repetem em cada etapa dela; nunca somar vl_meta diretamente nesta tabela."
            ),
            opcoes_leitura={"sep": ",", "encoding": "UTF-8"},  # sep ',' (com todos os campos entre aspas): os campos de texto livre têm vírgulas e quebravam a leitura; exportado com aspas, a ',' dentro do texto fica protegida e não vira coluna extra.
        ),
    "grp_entrega_projeto": FonteDados(
            nome="grp_entrega_projeto",
            arquivo="grp/grp_entrega_projeto.csv",
            formato="csv",
            descricao=(
                "Produtos do projeto no marco lógico."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_atividade_projeto": FonteDados(
            nome="grp_atividade_projeto",
            arquivo="grp/grp_atividade_projeto.csv",
            formato="csv",
            descricao=(
                "Atividades do projeto no marco lógico."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_matriz_responsabilidade": FonteDados(
            nome="grp_matriz_responsabilidade",
            arquivo="grp/grp_matriz_responsabilidade.csv",
            formato="csv",
            descricao=(
                " Quem responde por cada instrumento. Contém dados pessoais (LGPD): extrair apenas o necessário, nunca versionar o arquivo e restringir o acesso no painel."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
    "grp_tabela_uo": FonteDados(
            nome="grp_tabela_uo",
            arquivo="grp/grp_tabela_uo.csv",
            formato="csv",
            descricao=(
                "Tabela que consta todas as UOs e seus respectivos nomes."
            ),
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},  # sep ';': padrão do export do GRP (Excel pt-BR) — a ',' é o separador decimal dos valores (ex.: 133.829,20), então não pode separar colunas. header=0: a 1ª linha do arquivo traz os nomes das colunas (é o default do pandas, deixado explícito para documentar o layout).
        ),
        # -----------------------------------------------------------------------
        # Tabelas do SIAFI — arquivos avulsos em data/raw/siafi/
        # -----------------------------------------------------------------------
    "siafi_receita_arrecadada": FonteDados(
            nome="siafi_receita_arrecadada",
            arquivo="siafi/siafi_receita_arrecadada_*.csv",
            formato="csv",
            descricao=(
                "Tabela que consta todas as receitas arrecadadas"
            ),
            # sep ';': export do BusinessObjects (Excel pt-BR); ',' é decimal. header=0: 1ª linha traz os nomes.
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},
        ),
    "siafi_receita_anulada": FonteDados(
            nome="siafi_receita_anulada",
            arquivo="siafi/siafi_receita_anulada_*.csv",
            formato="csv",
            descricao=(
                "Receita anulada do SIAFI"
            ),
            # sep ';': export do BusinessObjects (Excel pt-BR); ',' é decimal. header=0: 1ª linha traz os nomes.
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},
        ),
    "siafi_receita_reclassificada": FonteDados(
            nome="siafi_receita_reclassificada",
            arquivo="siafi/siafi_receita_reclassific_*.csv",
            formato="csv",
            descricao=(
                "Receita reclassificada do SIAFI"
            ),
            # sep ';': export do BusinessObjects (Excel pt-BR); ',' é decimal. header=0: 1ª linha traz os nomes.
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},
        ),
    "siafi_despesa": FonteDados(
            nome="siafi_despesa",
            # só os CSVs anuais (siafi_despesa_AAAA.csv): o siafi_despesa_rp.csv tem outro layout
            arquivo="siafi/siafi_despesa_20*.csv",
            formato="csv",
            descricao=(
                "Despesa (empenho, liquidação e pagamento orçamentário) do SIAFI-MG por convênio"
            ),
            # sep ';': export do BusinessObjects (Excel pt-BR); ',' é decimal. header=0: 1ª linha traz os nomes.
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},
        ),
    "siafi_despesa_rp": FonteDados(
            nome="siafi_despesa_rp",
            arquivo="siafi/siafi_despesa_rp.csv",
            formato="csv",
            descricao=(
                "Despesa de Restos a Pagar (inscrito, pago, cancelado, retido) do SIAFI-MG por convênio"
            ),
            # sep ';': export do BusinessObjects; ',' é decimal. header=0: 1ª linha traz os nomes.
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},
        ),
    "siafi_receita_banco": FonteDados(
            nome="siafi_receita_banco",
            arquivo="siafi/siafi_receita_banco_*.csv",
            formato="csv",
            descricao=(
                "Receita arrecadada por banco do SIAFI"
            ),
            # sep ';': export do BusinessObjects (Excel pt-BR); ',' é decimal. header=0: 1ª linha traz os nomes.
            opcoes_leitura={"sep": ";", "encoding": "UTF-8", "header": 0},
        ),
}

