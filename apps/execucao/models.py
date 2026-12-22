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
      - nr_ano_exercicio só existe de 2023 em diante (nulo antes);
      - cd_classificacao_receita mistura o código sem pontos (até 2022) e o formato
        com pontos (2023+); cd_classificacao_receita_formatado só vem em 2002-2017.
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
    )  # formato misto: sem pontos até 2022, com pontos em 2023+
    cd_classificacao_receita_formatado = models.CharField(
        max_length=30, null=True, blank=True
    )  # só 2002-2017
    nr_ano_exercicio = models.IntegerField(null=True, blank=True)  # só 2023+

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
