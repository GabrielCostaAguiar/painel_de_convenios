# SIAFI · Receita Arrecadada (ETL até a carga)

Documento do que foi feito para levar a receita arrecadada do SIAFI (export do BusinessObjects) do CSV
ao banco, e por quê. Cobre ingestão, silver, model, migration e carga. **A gold está na seção 7.**

Origem da regra de negócio: `docs/bases qlikview.txt`, bloco `//Receita arrecadada` (linhas 4796–4971).

---

## 1. O problema: uma tabela, vários CSVs

A receita arrecadada chega em CSVs por período em `data/raw/siafi/`:

| Arquivo | Linhas | Anos (`Ano Exercício`) |
|---|---|---|
| `siafi_receita_arrec_2002_2017.csv` | 77.447 | 2002–2017 |
| `siafi_receita_arrec_2018_2022.csv` | 29.339 | 2018–2021 (2022 entra em janeiro) |
| `siafi_receita_arrec_2023_2026.csv` | 37.401 | 2023–2026 |
| `siafi_receita_arrec.csv` (sem sufixo) | 45.248 | 2022–2026 — **ignorado** |

O QlikView resolvia isso com um `Concatenate` por arquivo. Aqui a decisão foi **uma fonte, uma tabela,
um parquet**: os CSVs são empilhados no bronze e o resto do pipeline (silver, carga, validação) enxerga uma
tabela só.

**Por que um parquet só, e não um por CSV?**
- O CLAUDE.md exige o nome da fonte idêntico em 4 lugares (chave do `sources.py`, YAML, parquet e `partial`).
  Um parquet por CSV quebraria essa regra e o loader genérico (`carregar_tabela_generica`), que lê
  `silver/<fonte>.parquet`.
- Os períodos têm o mesmo layout (10 colunas) e não se sobrepõem em `Ano Exercício`. A divisão em arquivos é
  só um limite de tamanho da exportação, não uma diferença de significado.
- A origem de cada linha não se perde: coluna `nm_arquivo_origem` (seção 3).

**Por que o arquivo sem sufixo fica de fora?** Tem 2022–2026, mas só 36.540 das 45.248 linhas estão nos três
arquivos de período, e as datas dele terminam em 19/11/2026 (o `2023_2026` vai a 14/12/2026). É uma
extração mais antiga. Decisão do Gabriel (21/12/2026). O padrão `siafi_receita_arrec_*.csv` exige o `_`
antes do período e por isso não o casa.

**Rotina anual.** Em janeiro, os registros de 2022 entram em `…_2018_2022.csv`. Quando o universo do BO mudar,
será exportado um arquivo único novo (ex.: `siafi_receita_arrec_2023.csv`). Basta soltar na pasta: o
curinga o encontra. **Cuidado:** se o arquivo novo repetir anos que já estão num arquivo de período, as
linhas ficam duplicadas, porque não há chave natural para deduplicar. Ao trocar o recorte, retire ou
renomeie o arquivo que ficou coberto.

## 2. Ingestão (bronze)

| Arquivo | Mudança |
|---|---|
| `core/ingestion/sources.py` | `nome="siafi_receita_arrecadada"` (antes tinha `_*`, quebrando a regra dos 4 nomes) e `arquivo="siafi/siafi_receita_arrec_*.csv"`. Nova função `caminhos_existentes(caminho)`: expande o curinga (ordem alfabética) ou devolve o arquivo único; lista vazia = ausente. Sem Django, para poder ser usada em qualquer módulo. |
| `core/ingestion/readers.py` | `ler_fonte` lê cada arquivo que casa, empilha com `pd.concat` e acrescenta a coluna `arquivo_origem`. Fontes sem `*` se comportam como antes. |
| `core/transform/gerar_schemas.py` | `_amostra_fonte` aceita o curinga (antes testava `exists()` no caminho literal e descartava a fonte). |
| `core/validacao/arquivos.py` | `teste_arquivos_ausentes` e `teste_arquivos_antigos` aceitam o curinga; cada arquivo que casa é avaliado (um período velho aparece no relatório). `arquivos_esperados` não mudou. |

`arquivo_origem` entra **só em fontes com curinga**, mesmo que exista um arquivo só: assim o schema da silver
não depende de quantos arquivos há na pasta. É metadado de linhagem, não transformação do dado: o bronze
continua sem tratar nada.

Conferência: bronze com 144.187 linhas e 10+1 colunas = 77.447 + 29.339 + 37.401.

## 3. Silver

YAML `core/transform/schemas/siafi_receita_arrecadada.yaml`, editado à mão (o gerado automaticamente tratava
valor e ano como `texto` e mantinha nomes brutos). Sem `gerar_schemas --sobrescrever`.

| Coluna no CSV | Coluna silver | Tipo |
|---|---|---|
| Unidade Orcamentaria - Codigo | `cd_uo` | texto |
| Tipo ContratoConvenio Entrada - Cod | `cd_tipo_siafi` | texto (`'05'`) |
| ContratoConvenio Entrada | `nr_siafi` | texto (7 caracteres, **com zeros à esquerda**) |
| Fonte Recurso - Codigo | `cd_fonte_recurso` | texto |
| Classificacao Receita - Formatado | `cd_classificacao_receita_formatado` | texto |
| Classificacao Receita | `cd_classificacao_receita` | texto |
| Classificacao Receita - Descricao | `ds_classificacao_receita` | texto |
| Ano Exercicio Dados Receita Orcam | `nr_ano_exercicio` | inteiro |
| Data Registro Doc Arrecadacao | `dt_arrecadacao` | data |
| Valor Arrecadado Liquido | `vl_arrecadado_liquido` | decimal (`1.156,01` → `1156.01`) |
| (bronze) arquivo_origem | `nm_arquivo_origem` | texto |
| (derivada) | `siafi_uo` | `nr_siafi` + `cd_uo`, sem separador |

Decisões:
- **Códigos como texto**, inclusive `nr_siafi`. O QlikView fazia `1*[ContratoConvênio Entrada]`, o que
  removia os zeros. O SIGCON guarda o SIAFI com zeros (conferido pelo Gabriel), então a chave `siafi_uo` já
  nasce compatível. Remover zeros aqui quebraria a junção e a regra "códigos são texto" (CLAUDE.md §4).
- **`siafi_uo` derivada** pela função já registrada `montar_siafi_uo`, igual ao SIGCON.
- **Nada é excluído.** Linhas de UOs não operacionais (3.423) e valores negativos/estornos (171) ficam.
- **Sem `grao:`/`quarentena:`.** Não há chave natural (dois lançamentos iguais no mesmo dia são legítimos),
  então não se declara unicidade. Não há duplicatas 100% idênticas hoje.

Resultado: `data/silver/siafi_receita_arrecadada.parquet`, 144.187 linhas × 12 colunas, sem nulos.
O total de `vl_arrecadado_liquido` (R$ 42.334.774.850,70) é igual à soma dos três CSVs convertida
independentemente.

## 4. Banco

- **Model** `SiafiReceitaArrecadada` em `apps/execucao/models.py` (app `execucao`, ARQUITETURA §4: o SIAFI e a
  sub-aba Arrecadação ficam lá). Campos com os mesmos nomes das colunas do parquet; `vl_` em
  `Decimal(15,2)`; `nr_`/`cd_` em `CharField`; sem `ForeignKey`; sem `unique`. Índices em `siafi_uo`,
  `nr_ano_exercicio`, `cd_uo` e `nr_siafi`.
- **Tabela** `siafi_receita_arrecadada` (`db_table` explícito). O padrão `<app>_<tabela>` daria
  `execucao_receita_arrecadada`; usei o prefixo do sistema de origem para coincidir com a fonte e o parquet.
  O app `execucao` agrega as fontes SIAFI (anulada, banco, despesa virão com o mesmo prefixo).
- **Migration** `apps/execucao/migrations/0001_initial.py`, revisada com `sqlmigrate`: só `CREATE TABLE`
  e `CREATE INDEX`, sem `REFERENCES`, `varchar` nos códigos e `numeric(15,2)` no valor.
  O `migrate` é executado pelo Gabriel.
- **Loader** `apps/execucao/loader.py` (`carregar_siafi_receita_arrecadada` + `_LOADERS_EXECUCAO`) e
  **comando** `carregar_execucao` (subclasse de `ComandoCarga`, um por app).

## 5. Como rodar

```powershell
python manage.py rodar_ingestao siafi_receita_arrecadada
python manage.py rodar_silver   siafi_receita_arrecadada
python manage.py migrate execucao                      # uma vez; executado pelo Gabriel
python manage.py carregar_execucao                     # apaga e recarrega a tabela
```

## 6. Testes

Ainda não há testes automatizados para esta fonte (decisão do Gabriel: testes ficam para depois). A conferência
feita à mão: bronze = soma das linhas dos 3 CSVs; total de valor da silver = soma independente dos CSVs; gold com
as mesmas linhas e o mesmo valor da fonte.

## 7. Gold: `gold.vw_receita_arrecadada`

Arquivo `apps/execucao/sql/gold/001_vw_receita_arrecadada.sql` (view + 5 SELECTs de validação) e model
`GoldReceitaArrecadada` (`managed = False`, sem migration). Grão: **1 linha por lançamento de arrecadação**;
nada é descartado (144.187 linhas = fonte, diferença de valor 0,00).

| Campo da tela | Coluna da view | Origem |
|---|---|---|
| UO | `cd_uo`, `nm_uo` | silver; nome da UO no exercício mais recente de `sigcon_tabela_uo` (CTE com 1 linha por UO) |
| Tipo SIAFI | `cd_tipo_siafi`, `ds_tipo_siafi` | silver + mapa único de Tipo SIAFI |
| Nº SIAFI | `nr_siafi` (+ `siafi_uo`) | silver, **com zeros à esquerda** (igual ao SIGCON; sem conversão numérica) |
| Ano exercício receita | `nr_ano_exercicio` | silver |
| Código classificação receita | `cd_classificacao_receita` (+ `_formatado`) | silver |
| Tipo de Receita | `cd_tipo_receita`, `ds_tipo_receita` | `LEFT(cd_classificacao_receita, 2)` + mapa |
| Fonte | `cd_fonte_recurso` | silver |
| Receita arrecadada (R$) | `vl_arrecadado_liquido` | silver |
| Classificação receita (descrição) | `ds_classificacao_receita` | silver |
| Data da arrecadação | `dt_arrecadacao` | silver (Data Registro Doc Arrecadação) |

Extras: `fl_uo_excluida` (UO em `UOS_EXCLUIR`, 3.423 linhas), `nm_arquivo_origem` e `ds_uo` (`cd_uo - nm_uo`,
usado na tela; fica por último na lista de colunas porque `CREATE OR REPLACE VIEW` só aceita coluna nova no fim).

**Tipo de Receita.** No QlikView era `left([Classificação Receita], 2)` seguido do `Mapareceita`
(`13 Rendimento`, `17 Receita Corrente`, `19 Restituição`, `24 Receita de Capital`; o mesmo mapa está em
`core/referencia/tipos_receita.csv`). Os dois primeiros dígitos de `cd_classificacao_receita` coincidem com os
do formatado sem pontos nas 144.187 linhas, então o formato antigo/novo não atrapalha. O mapa está
embutido na view (`VALUES`), porque a gold é SQL puro e não lê o CSV.

**Tipo `29`.** Entrou no mapa como "Receita de Capital" (81 linhas, R$ 13,97 bi, rompimento da barragem de
Brumadinho; decisão do Gabriel em 21/12/2026), na view e em `core/referencia/tipos_receita.csv`. Ficou fora do
mapa só o código `0` ("SEM INFORMACAO", 632 linhas, R$ 34,4 mi), com `ds_tipo_receita` NULL; a view não inventa
descrição.

**Outros pontos:**
- 1.268 linhas da UO `9999` (2020–2026) ficam sem `nm_uo`: ela não existe em `sigcon_tabela_uo`.
- "Registro Receita" e "Data da Arrecadação" são o mesmo campo: `dt_arrecadacao` (Data Registro Doc Arrecadação na fonte).
- Fica para depois: o QlikView também calculava `Rendimento_restituição` e `Restituição` (valor condicionado ao
  tipo 13/19); o de-para de SIAFI atual (`depara_siafi`); e a chave `siafi_uo` com o convênio.
- Exercício e data: `nr_ano_exercicio` não é o ano de `dt_arrecadacao` (o arquivo `2002_2017` tem datas até
  08/01/2018). A view expõe os dois; a tela decide qual usar.

Para aplicar (cria o schema objeto, não mexe em dado): rodar o SQL no banco, por exemplo
`psql -f apps/execucao/sql/gold/001_vw_receita_arrecadada.sql`.

## 8. Tela (Execução Estadual › Arrecadação)

Replica o modelo do SIGCON no app `execucao`; o `execucao` não importa nenhum outro app, só `core.web`.

| Arquivo | Papel |
|---|---|
| `apps/execucao/services.py` | `get_arrecadacao_qs(filtros)` e opções dos filtros; lê só `GoldReceitaArrecadada` |
| `apps/execucao/views/_filtros.py` | `execucao_render` (tabela, paginação 25, totais), `execucao_exportar`, `execucao_em_construcao` |
| `apps/execucao/views/arrecadacao.py` | colunas, campos, larguras e consulta da aba (tela e export usam a mesma) |
| `apps/execucao/views/_subabas.py` | lista única das 9 sub-abas |
| `apps/execucao/views/em_construcao.py` | views das 8 sub-abas sem dados |
| `apps/execucao/views/exports.py` | `arrecadacao_export_csv` / `_xlsx` |
| `apps/execucao/urls.py` | rotas; `/execucao/` continua sendo a raiz (agora a Arrecadação) |
| `templates/execucao/` | `execucao_generico.html`, `execucao_em_construcao.html`, `_subtabs.html`, `_filtros.html` |

Sub-abas: Arrecadação · Execução (SIAFI) · Execução (PCASP) · Crédito e Cota · Controle Contrapartida · Conta
Bancária (Receita) · Saldo Conta Bancária (PCASP) · Estimativa Receita · Portal de Compras (SIAD). Só a
Arrecadação tem dados; as outras 8 mostram "Em desenvolvimento" com as sub-abas no topo. Para dar dados a uma
delas: ingerir a fonte, criar a gold e trocar a entrada de `em_construcao.py` por um módulo como `arrecadacao.py`.

Filtros da Arrecadação (OR dentro do campo, AND entre campos): ano do exercício, UO (código e nome), Nº SIAFI,
Tipo SIAFI, Tipo de receita e Fonte. **As UOs não operacionais ficam escondidas por padrão**, como no QlikView;
marcar "Incluir" em "UOs não operacionais" as traz de volta (o total da tela, portanto, é menor que o da view).
Os totais somam todo o filtrado, não só a página.

Colunas: UO · Tipo SIAFI · Nº SIAFI · Ano Exercício Receita · Código Classificação Receita · Tipo de Receita ·
Fonte · Receita Arrecadada (R$) · Classificação Receita · Data da Arrecadação.

## 9. Pendências

- Validação (`validar_execucao`): precisa de um model de resultado próprio do app (hoje só o SIGCON tem
  `ResultadoValidacao`). Sugestão de testes: soma por `nm_arquivo_origem`, linhas sem `siafi_uo`, arquivos
  ausentes/antigos (`core/validacao/arquivos.py` já aceita o curinga).
- Decidir o tratamento do código de tipo de receita `0` ("SEM INFORMACAO").
- Classificação da receita muda de formato em 2018 (`1.3.2.5.00.00.00` → `1321.00.1.1.01.000`): para agrupar por
  classificação entre períodos é preciso um de-para ou o prefixo de 4 dígitos.
- Entrada em `rodar_pipeline`, quando for hora.
