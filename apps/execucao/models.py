"""
Models da aba Execução Estadual (SIAFI-MG).

Um model por tabela silver; os nomes dos campos são IGUAIS às colunas do parquet
(bloco "renomear" do YAML em core/transform/schemas/), o que permite o loader
genérico (core/carga/loader.py), sem de-para escrito à mão.

São tabelas planas, sem nenhuma ForeignKey: as ligações com o convênio ficam na
gold, em SQL. O grão é declarado em cada classe, mas NÃO é imposto por constraint:
a carga nunca descarta linha com dado.

Nome da tabela: `siafi_<tabela>` (igual ao da fonte/parquet), não `execucao_<tabela>`.
O prefixo é o do sistema de origem; o app `execucao` agrega as fontes SIAFI.
"""

from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


# ---------------------------------------------------------------------------
# siafi_receita_arrecadada
# Grão: 1 linha por lançamento de arrecadação (sem chave natural; repetição de
# valores é legítima). Carga: full refresh a partir da silver, que empilha as
# CSVs siafi_receita_arrec_*.csv (de qual veio cada linha: nm_arquivo_origem).
# ---------------------------------------------------------------------------
class SiafiReceitaArrecadada(models.Model):
    """
    Receita arrecadada por convênio no SIAFI-MG (export do BusinessObjects).

    Fonte: data/silver/siafi_receita_arrecadada.parquet

    Atenção para a gold (a silver só tipa):
      - nr_siafi preserva zeros à esquerda (7 caracteres), como no SIGCON;
      - cd_classificacao_receita_formatado muda de formato entre 2002-2017 e 2018+;
      - cd_tipo_siafi ('05', '08'...) é traduzido pelo mapa de Tipo SIAFI;
      - tipo de receita = primeiros 2 dígitos de cd_classificacao_receita;
      - UOs não operacionais (UOS_EXCLUIR) são filtradas na consulta, não na carga.
    """

    # --- Chaves ---
    siafi_uo = models.CharField(
        max_length=30, db_index=True, null=True, blank=True
    )  # (derivada: nr_siafi || cd_uo)
    nr_siafi = models.CharField(
        max_length=20, null=True, blank=True
    )  # ContratoConvênio Entrada (com zeros à esquerda)
    cd_uo = models.CharField(
        max_length=10, null=True, blank=True
    )  # Unidade Orçamentária - Código
    cd_tipo_siafi = models.CharField(
        max_length=5, null=True, blank=True
    )  # Tipo ContratoConvênio Entrada - Cod

    # --- Classificação da receita ---
    cd_fonte_recurso = models.CharField(
        max_length=10, null=True, blank=True
    )  # Fonte Recurso - Código
    cd_classificacao_receita = models.CharField(
        max_length=20, null=True, blank=True
    )  # Classificação Receita (sem pontos)
    cd_classificacao_receita_formatado = models.CharField(
        max_length=30, null=True, blank=True
    )  # Classificação Receita - Formatado (formato muda em 2018)
    ds_classificacao_receita = models.CharField(
        max_length=255, null=True, blank=True
    )  # Classificação Receita - Descrição

    # --- Arrecadação ---
    nr_ano_exercicio = models.IntegerField(
        null=True, blank=True
    )  # Ano Exercício Dados Receita Orçam
    dt_arrecadacao = models.DateField(
        null=True, blank=True
    )  # Data Registro Doc Arrecadação
    vl_arrecadado_liquido = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Arrecadado Líquido

    # --- Rastreabilidade ---
    nm_arquivo_origem = models.CharField(
        max_length=100, null=True, blank=True
    )  # CSV de período de onde a linha veio (acrescentado no bronze)

    class Meta:
        db_table = "siafi_receita_arrecadada"
        verbose_name = "Receita arrecadada SIAFI"
        verbose_name_plural = "Receitas arrecadadas SIAFI"
        indexes = [
            models.Index(fields=["nr_ano_exercicio"], name="idx_rec_arrec_ano"),
            models.Index(fields=["cd_uo"], name="idx_rec_arrec_uo"),
            models.Index(fields=["nr_siafi"], name="idx_rec_arrec_siafi"),
        ]

    def __str__(self):
        return f"{self.siafi_uo or '—'} / {self.dt_arrecadacao or '—'}"


# ---------------------------------------------------------------------------
# siafi_receita_anulada
# Grão: 1 linha por lançamento de anulação (sem chave natural).
# Carga: full refresh a partir da silver, que empilha as CSVs siafi_receita_anu_*.csv
# (de qual veio cada linha: nm_arquivo_origem).
# ---------------------------------------------------------------------------
class SiafiReceitaAnulada(models.Model):
    """
    Receita anulada por convênio no SIAFI-MG (lado ORIGEM da anulação; export do BusinessObjects).

    Fonte: data/silver/siafi_receita_anulada.parquet

    Atenção para a gold (a silver só tipa): ver docs/siafi_receitas_anulada_reclassificada_banco.md.
    """

    # --- Chaves ---
    siafi_uo = models.CharField(
        max_length=30, db_index=True, null=True, blank=True
    )  # (derivada: nr_siafi || cd_uo)
    nr_siafi = models.CharField(
        max_length=20, null=True, blank=True
    )  # Contrato Convênio Origem Anulação (SEM zeros à esquerda neste export: a gold faz o LPAD de 7)
    cd_uo = models.CharField(
        max_length=10, null=True, blank=True
    )  # Unidade Orçamentária - Código
    cd_tipo_siafi = models.CharField(
        max_length=5, null=True, blank=True
    )  # Tipo Contrato Convênio Origem Anul/Rec (sem zero à esquerda: '5', não '05')

    # --- Classificação da receita ---
    cd_fonte_recurso = models.CharField(
        max_length=10, null=True, blank=True
    )  # Fonte Recurso Origem - Código
    cd_classificacao_receita = models.CharField(
        max_length=20, null=True, blank=True
    )  # Código sem pontos; NULO de 2023 em diante (o export deixou de trazê-lo)
    cd_classificacao_receita_formatado = models.CharField(
        max_length=30, null=True, blank=True
    )  # Classificação formatada (formato muda em 2018)
    ds_classificacao_receita = models.CharField(
        max_length=255, null=True, blank=True
    )  # Descrição da classificação
    nr_ano_exercicio = models.IntegerField(null=True, blank=True)  # Ano Exercício

    # --- Valor ---
    vl_anulado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Anulação/Reclassificação Rec (NEGATIVO, como vem do SIAFI)

    # --- Rastreabilidade ---
    nm_arquivo_origem = models.CharField(
        max_length=100, null=True, blank=True
    )  # CSV de período de onde a linha veio (acrescentado no bronze)

    class Meta:
        db_table = "siafi_receita_anulada"
        verbose_name = "Receita anulada SIAFI"
        verbose_name_plural = "Receitas anuladas SIAFI"
        indexes = [
            models.Index(fields=["nr_ano_exercicio"], name="idx_rec_anu_ano"),
            models.Index(fields=["cd_uo"], name="idx_rec_anu_uo"),
            models.Index(fields=["nr_siafi"], name="idx_rec_anu_siafi"),
        ]

    def __str__(self):
        return f"{self.siafi_uo or '—'} / {self.nr_ano_exercicio or '—'}"


# ---------------------------------------------------------------------------
# siafi_receita_reclassificada
# Grão: 1 linha por lançamento de reclassificação (sem chave natural).
# Carga: full refresh a partir da silver, que empilha as CSVs siafi_receita_recla_*.csv
# (de qual veio cada linha: nm_arquivo_origem).
# ---------------------------------------------------------------------------
class SiafiReceitaReclassificada(models.Model):
    """
    Receita reclassificada no SIAFI-MG (lado DESTINO: convênio, fonte e classificação de destino).

    Fonte: data/silver/siafi_receita_reclassificada.parquet

    Atenção para a gold (a silver só tipa): ver docs/siafi_receitas_anulada_reclassificada_banco.md.
    """

    # --- Chaves ---
    siafi_uo = models.CharField(
        max_length=30, db_index=True, null=True, blank=True
    )  # (derivada: nr_siafi || cd_uo)
    nr_siafi = models.CharField(
        max_length=20, null=True, blank=True
    )  # Contrato Convênio Destino Anulação/Reclassif (SEM zeros à esquerda neste export: a gold faz o LPAD de 7)
    cd_uo = models.CharField(
        max_length=10, null=True, blank=True
    )  # Unidade Orçamentária - Código
    cd_tipo_siafi = models.CharField(
        max_length=5, null=True, blank=True
    )  # Tipo Contrato Convênio Destino Anul/Rec - Cod (sem zero à esquerda: '5', não '05')

    # --- Classificação da receita ---
    cd_fonte_recurso = models.CharField(
        max_length=10, null=True, blank=True
    )  # Fonte Recurso Destino - Código
    cd_classificacao_receita = models.CharField(
        max_length=20, null=True, blank=True
    )  # Código sem pontos; NULO de 2023 em diante (o export deixou de trazê-lo)
    cd_classificacao_receita_formatado = models.CharField(
        max_length=30, null=True, blank=True
    )  # Classificação formatada (formato muda em 2018)
    ds_classificacao_receita = models.CharField(
        max_length=255, null=True, blank=True
    )  # Descrição da classificação
    nr_ano_exercicio = models.IntegerField(null=True, blank=True)  # Ano Exercício

    # --- Valor ---
    vl_reclassificado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Anulação/Reclassificação Rec

    # --- Rastreabilidade ---
    nm_arquivo_origem = models.CharField(
        max_length=100, null=True, blank=True
    )  # CSV de período de onde a linha veio (acrescentado no bronze)

    class Meta:
        db_table = "siafi_receita_reclassificada"
        verbose_name = "Receita reclassificada SIAFI"
        verbose_name_plural = "Receitas reclassificadas SIAFI"
        indexes = [
            models.Index(fields=["nr_ano_exercicio"], name="idx_rec_recla_ano"),
            models.Index(fields=["cd_uo"], name="idx_rec_recla_uo"),
            models.Index(fields=["nr_siafi"], name="idx_rec_recla_siafi"),
        ]

    def __str__(self):
        return f"{self.siafi_uo or '—'} / {self.nr_ano_exercicio or '—'}"


# ---------------------------------------------------------------------------
# siafi_receita_banco
# Grão: 1 linha por lançamento de arrecadação em uma conta bancária (sem chave
# natural). Carga: full refresh a partir da silver, que empilha as CSVs
# siafi_receita_banco_*.csv (de qual veio cada linha: nm_arquivo_origem).
# ---------------------------------------------------------------------------
class SiafiReceitaBanco(models.Model):
    """
    Arrecadação por conta bancária no SIAFI-MG: o mesmo convênio/fonte da
    arrecadação, com banco, agência e conta onde o valor entrou.

    Fonte: data/silver/siafi_receita_banco.parquet

    Atenção para a gold (a silver só tipa): ver docs/siafi_receitas_anulada_reclassificada_banco.md.
      - nr_ano_exercicio existe em todos os períodos (a coluna é unificada no YAML);
      - cd_classificacao_receita é MISTA: sem pontos até 2021 e com pontos de 2022 em
        diante (a gold normaliza com replace de '.');
      - cd_classificacao_receita_codigo (sem pontos) só existe de 2022 em diante;
        cd_classificacao_receita_formatado só vem em 2002-2017.
    """

    # --- Chaves ---
    siafi_uo = models.CharField(
        max_length=30, db_index=True, null=True, blank=True
    )  # (derivada: nr_siafi || cd_uo)
    nr_siafi = models.CharField(
        max_length=20, null=True, blank=True
    )  # ContratoConvênio Entrada (com zeros à esquerda)
    cd_uo = models.CharField(
        max_length=10, null=True, blank=True
    )  # Unidade Orçamentária - Código
    cd_tipo_siafi = models.CharField(
        max_length=5, null=True, blank=True
    )  # Tipo ContratoConvênio Entrada - Cod ('05')
    cd_fonte_recurso = models.CharField(
        max_length=10, null=True, blank=True
    )  # Fonte Recurso - Código

    # --- Classificação da receita (parcial: depende do período) ---
    cd_classificacao_receita = models.CharField(
        max_length=30, null=True, blank=True
    )  # formato misto: sem pontos até 2021, com pontos de 2022 em diante
    cd_classificacao_receita_formatado = models.CharField(
        max_length=30, null=True, blank=True
    )  # só 2002-2017
    cd_classificacao_receita_codigo = models.CharField(
        max_length=30, null=True, blank=True
    )  # Classificação Receita - Código (sem pontos); só 2022+
    nr_ano_exercicio = models.IntegerField(null=True, blank=True)  # Ano Exercício

    # --- Conta bancária ---
    nm_banco = models.CharField(max_length=100, null=True, blank=True)  # Banco - Nome
    cd_banco = models.CharField(max_length=5, null=True, blank=True)  # Banco - Código ('001')
    cd_agencia = models.CharField(
        max_length=10, null=True, blank=True
    )  # Agência Bancária - Código
    nr_conta = models.CharField(
        max_length=20, null=True, blank=True
    )  # Conta Bancária - Número (com zeros à esquerda)

    # --- Valor ---
    vl_arrecadado_liquido = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Arrecadado Líquido

    # --- Rastreabilidade ---
    nm_arquivo_origem = models.CharField(
        max_length=100, null=True, blank=True
    )  # CSV de período de onde a linha veio (acrescentado no bronze)

    class Meta:
        db_table = "siafi_receita_banco"
        verbose_name = "Receita por banco SIAFI"
        verbose_name_plural = "Receitas por banco SIAFI"
        indexes = [
            models.Index(fields=["cd_uo"], name="idx_rec_banco_uo"),
            models.Index(fields=["nr_siafi"], name="idx_rec_banco_siafi"),
        ]

    def __str__(self):
        return f"{self.siafi_uo or '—'} / {self.nm_banco or '—'}"


# ---------------------------------------------------------------------------
# siafi_despesa
# Grão: 1 linha por lançamento de empenho (sem chave natural; a repetição é
# legítima: nr_empenho + nr_ano_empenho + cd_uo identificam o empenho, mas podem
# repetir por credor/item). Carga: full refresh a partir da silver, que empilha as
# CSVs siafi_despesa_AAAA.csv (de qual veio cada linha: nm_arquivo_origem).
# ---------------------------------------------------------------------------
class SiafiDespesa(models.Model):
    """
    Despesa por convênio no SIAFI-MG (export do BusinessObjects): empenhado,
    liquidado e pago orçamentário.

    Fonte: data/silver/siafi_despesa.parquet

    Atenção para a gold (a silver só tipa):
      - nr_siafi preserva zeros à esquerda (7 caracteres), como no SIGCON;
      - cd_natureza_dea e cd_elemento_dea (DEA) só existem de 2022 em diante
        (cd_elemento_dea é nulo até 2021); cd_natureza_dea tem 8 dígitos ou 0;
      - cd_tipo_siafi é traduzido pelo mapa de Tipo SIAFI;
      - UOs não operacionais (UOS_EXCLUIR) são filtradas na consulta, não na carga.
    """

    # --- Chaves ---
    siafi_uo = models.CharField(
        max_length=30, db_index=True, null=True, blank=True
    )  # (derivada: nr_siafi || cd_uo)
    nr_siafi = models.CharField(
        max_length=20, null=True, blank=True
    )  # ContratoConvênio Entrada (com zeros à esquerda)
    cd_uo = models.CharField(
        max_length=10, null=True, blank=True
    )  # Unidade Orçamentária - Código
    cd_tipo_siafi = models.CharField(
        max_length=5, null=True, blank=True
    )  # Tipo ContratoConvênio Entrada - Cod

    # --- Empenho ---
    nr_ano_empenho = models.IntegerField(
        null=True, blank=True
    )  # Ano Exercício Dados Empenho
    nr_empenho = models.CharField(
        max_length=20, null=True, blank=True
    )  # Número Empenho
    dt_empenho = models.DateField(
        null=True, blank=True
    )  # Data Registro Doc Empenho

    # --- Unidades e ação ---
    cd_ue = models.CharField(
        max_length=10, null=True, blank=True
    )  # Unidade Executora - Código
    cd_upg = models.CharField(
        max_length=20, null=True, blank=True
    )  # Unid Programação Gasto - Código
    ds_upg = models.CharField(
        max_length=255, null=True, blank=True
    )  # Unid Programação Gasto - Descrição
    cd_acao = models.CharField(
        max_length=20, null=True, blank=True
    )  # Projeto Atividade - Código

    # --- Natureza da despesa ---
    cd_categoria_economica = models.CharField(
        max_length=5, null=True, blank=True
    )  # Categoria Econômica Despesa - Código
    cd_grupo_despesa = models.CharField(
        max_length=5, null=True, blank=True
    )  # Grupo Despesa - Código
    cd_modalidade_aplicacao = models.CharField(
        max_length=5, null=True, blank=True
    )  # Modalidade Aplicação - Código
    cd_elemento_despesa = models.CharField(
        max_length=5, null=True, blank=True
    )  # Elemento Despesa - Código
    cd_item_despesa = models.CharField(
        max_length=5, null=True, blank=True
    )  # Item Despesa - Código
    cd_natureza_dea = models.CharField(
        max_length=10, null=True, blank=True
    )  # Natureza Despesa Origem DEA (8 dígitos ou 0)
    cd_elemento_dea = models.CharField(
        max_length=5, null=True, blank=True
    )  # Elemento Origem DEA (só 2022+)

    # --- Fonte e procedência ---
    cd_fonte_recurso = models.CharField(
        max_length=10, null=True, blank=True
    )  # Fonte Recurso - Código
    cd_procedencia = models.CharField(
        max_length=10, null=True, blank=True
    )  # Procedência - Código

    # --- Credor ---
    nr_cnpj_cpf_credor = models.CharField(
        max_length=30, null=True, blank=True
    )  # CNPJ/CPF Credor - Formatado
    nm_credor = models.CharField(
        max_length=255, null=True, blank=True
    )  # Razão Social Credor

    # --- Valores ---
    vl_empenhado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Despesa Empenhada
    vl_liquidado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Despesa Liquidada
    vl_pago_orcamentario = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Pago Orçamentário

    # --- Rastreabilidade ---
    nm_arquivo_origem = models.CharField(
        max_length=100, null=True, blank=True
    )  # CSV anual de onde a linha veio (acrescentado no bronze)

    class Meta:
        db_table = "siafi_despesa"
        verbose_name = "Despesa SIAFI"
        verbose_name_plural = "Despesas SIAFI"
        indexes = [
            models.Index(fields=["nr_ano_empenho"], name="idx_desp_ano"),
            models.Index(fields=["cd_uo"], name="idx_desp_uo"),
            models.Index(fields=["nr_siafi"], name="idx_desp_siafi"),
        ]

    def __str__(self):
        return f"{self.siafi_uo or '—'} / {self.nr_empenho or '—'}"


# ---------------------------------------------------------------------------
# siafi_despesa_rp
# Fluxo PRÓPRIO, separado de siafi_despesa: Restos a Pagar. A linha é o empenho de
# ORIGEM (nr_empenho_origem + nr_ano_empenho_origem) com os movimentos de RP; não
# há "Ano Exercício" nem "Número Empenho" do exercício. Grão: sem chave natural
# (repetição legítima por credor/item). Fonte: arquivo único siafi_despesa_rp.csv
# (sem nm_arquivo_origem). Carga: full refresh a partir da silver.
# ---------------------------------------------------------------------------
class SiafiDespesaRp(models.Model):
    """
    Despesa de Restos a Pagar por convênio no SIAFI-MG (export do BusinessObjects).

    Fonte: data/silver/siafi_despesa_rp.parquet

    Atenção para a gold (a silver só tipa):
      - nr_siafi vem sem zeros à esquerda; siafi_uo usa o SIAFI sem zeros (como o SIGCON);
      - vl_* são movimentos de RP (inscrito, pago, cancelado, retido, anulações,
        processado e não processado), NÃO o empenhado/liquidado/pago do exercício;
      - UOs não operacionais (UOS_EXCLUIR) são filtradas na consulta, não na carga.
    """

    # --- Chaves ---
    siafi_uo = models.CharField(
        max_length=30, db_index=True, null=True, blank=True
    )  # (derivada: nr_siafi sem zeros à esquerda || cd_uo)
    nr_siafi = models.CharField(
        max_length=20, null=True, blank=True
    )  # ContratoConvênio Entrada
    cd_uo = models.CharField(
        max_length=10, null=True, blank=True
    )  # Unidade Orçamentária - Código
    cd_tipo_siafi = models.CharField(
        max_length=5, null=True, blank=True
    )  # Tipo ContratoConvênio Entrada - Cod

    # --- Empenho de origem ---
    nr_empenho_origem = models.CharField(
        max_length=20, null=True, blank=True
    )  # Empenho Origem Restos a Pagar
    nr_ano_empenho_origem = models.IntegerField(
        null=True, blank=True
    )  # Ano Empenho Origem Restos a Pagar
    dt_empenho = models.DateField(
        null=True, blank=True
    )  # Data Registro Doc Empenho

    # --- Unidades e ação ---
    cd_ue = models.CharField(
        max_length=10, null=True, blank=True
    )  # Unidade Executora - Código
    cd_upg = models.CharField(
        max_length=20, null=True, blank=True
    )  # Unid Programação Gasto - Código
    ds_upg = models.CharField(
        max_length=255, null=True, blank=True
    )  # Unid Programação Gasto - Descrição
    cd_acao = models.CharField(
        max_length=20, null=True, blank=True
    )  # Projeto Atividade - Código

    # --- Natureza da despesa ---
    cd_categoria_economica = models.CharField(max_length=5, null=True, blank=True)
    cd_grupo_despesa = models.CharField(max_length=5, null=True, blank=True)
    cd_modalidade_aplicacao = models.CharField(max_length=5, null=True, blank=True)
    cd_elemento_despesa = models.CharField(max_length=5, null=True, blank=True)
    cd_item_despesa = models.CharField(max_length=5, null=True, blank=True)
    cd_natureza_dea = models.CharField(
        max_length=10, null=True, blank=True
    )  # Natureza Despesa Origem DEA (8 dígitos)
    cd_elemento_dea = models.CharField(
        max_length=5, null=True, blank=True
    )  # Elemento Origem DEA

    # --- Fonte e procedência ---
    cd_fonte_recurso = models.CharField(max_length=10, null=True, blank=True)
    cd_procedencia = models.CharField(max_length=10, null=True, blank=True)

    # --- Credor ---
    nr_cnpj_cpf_credor = models.CharField(
        max_length=30, null=True, blank=True
    )  # CNPJ/CPF Credor - Formatado
    nm_credor = models.CharField(
        max_length=255, null=True, blank=True
    )  # Razão Social Credor

    # --- Valores (movimentos de restos a pagar) ---
    vl_retencao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Retenção Processado
    vl_retencao_nao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Retenção Não Processado
    vl_restabelecido_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Restabelecido Processado
    vl_restabelecido_nao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Restabelecido Não Processado
    vl_pago_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Pago Processado
    vl_pago_nao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Pago Não Processado
    vl_liquidado_retido = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Liquidado Retido
    vl_inscrito_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Inscrito Processado
    vl_inscrito_nao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Inscrito Não Processado
    vl_liquidado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Despesa Liquidada
    vl_cancelado_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Cancelado Processado
    vl_cancelado_nao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Cancelado Não Processado
    vl_anulacao_retencao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Anulação Retenção Processado
    vl_anulacao_retencao_nao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Anulação Retenção Não Proc
    vl_anulacao_pagto_nao_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Anulação Pagto Não Processado
    vl_anulacao_pagamento_processado = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True
    )  # Valor Anulação Pagamento Processado

    class Meta:
        db_table = "siafi_despesa_rp"
        verbose_name = "Despesa de restos a pagar SIAFI"
        verbose_name_plural = "Despesas de restos a pagar SIAFI"
        indexes = [
            models.Index(fields=["nr_ano_empenho_origem"], name="idx_desp_rp_ano"),
            models.Index(fields=["cd_uo"], name="idx_desp_rp_uo"),
            models.Index(fields=["nr_siafi"], name="idx_desp_rp_siafi"),
        ]

    def __str__(self):
        return f"{self.siafi_uo or '—'} / {self.nr_empenho_origem or '—'}"


# ---------------------------------------------------------------------------
# Gold (views criadas por apps/execucao/sql/gold/*.sql; managed=False, sem migration)
# ---------------------------------------------------------------------------
class GoldReceitaArrecadada(models.Model):
    """
    View gold da receita arrecadada (gold.vw_receita_arrecadada).
    Grão: 1 lançamento de arrecadação. Nada é descartado; UOs não operacionais
    ficam marcadas em fl_uo_excluida.
    """

    # --- Chaves ---
    id = models.BigIntegerField(primary_key=True)  # ROW_NUMBER() da view
    siafi_uo = models.CharField(max_length=30, null=True, blank=True)
    cd_uo = models.CharField(max_length=10, null=True, blank=True)
    nm_uo = models.TextField(null=True, blank=True)
    ds_uo = models.TextField(null=True, blank=True)  # 'cd_uo - nm_uo' (só cd_uo se sem nome)
    cd_tipo_siafi = models.CharField(max_length=5, null=True, blank=True)
    ds_tipo_siafi = models.TextField(null=True, blank=True)
    nr_siafi = models.CharField(max_length=20, null=True, blank=True)  # com zeros à esquerda

    # --- Classificação da receita ---
    nr_ano_exercicio = models.IntegerField(null=True, blank=True)
    cd_classificacao_receita = models.CharField(max_length=20, null=True, blank=True)
    cd_classificacao_receita_formatado = models.CharField(max_length=30, null=True, blank=True)
    cd_tipo_receita = models.CharField(max_length=2, null=True, blank=True)  # left(cd_classificacao_receita, 2)
    ds_tipo_receita = models.TextField(null=True, blank=True)  # NULL se o código não está no mapa
    cd_fonte_recurso = models.CharField(max_length=10, null=True, blank=True)
    ds_classificacao_receita = models.TextField(null=True, blank=True)

    # --- Arrecadação ---
    vl_arrecadado_liquido = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    dt_arrecadacao = models.DateField(null=True, blank=True)

    # --- Controle ---
    fl_uo_excluida = models.BooleanField(default=False)  # UO em UOS_EXCLUIR
    nm_arquivo_origem = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'gold"."vw_receita_arrecadada'
        verbose_name = "Receita Arrecadada (Gold)"

    def __str__(self):
        return f"{self.siafi_uo or '—'} | {self.dt_arrecadacao or '—'}"


# ---------------------------------------------------------------------------
# Resultado da validação (dq_resultado_validacao_execucao)
# ---------------------------------------------------------------------------
class ResultadoValidacao(models.Model):
    """
    Resultado de cada teste do catálogo (apps/execucao/validacao/catalogo.py), um
    conjunto por execução de `validar_execucao`. O banco só guarda a fotografia da
    última carga; este é o histórico de qualidade e a evidência para auditoria.
    """

    execucao = models.UUIDField(db_index=True)
    dt_execucao = models.DateTimeField(auto_now_add=True)
    id_teste = models.CharField(max_length=20)
    tabela = models.CharField(max_length=80)
    descricao = models.TextField(null=True, blank=True)
    severidade = models.CharField(
        max_length=6, choices=[("ERRO", "Erro"), ("ALERTA", "Alerta")]
    )
    status = models.CharField(
        max_length=6, choices=[("PASSOU", "Passou"), ("FALHOU", "Falhou")]
    )
    qt_falhas = models.IntegerField(null=True, blank=True)
    amostra = models.JSONField(default=list, encoder=DjangoJSONEncoder)

    class Meta:
        db_table = "dq_resultado_validacao_execucao"
        ordering = ["-dt_execucao", "id_teste"]
