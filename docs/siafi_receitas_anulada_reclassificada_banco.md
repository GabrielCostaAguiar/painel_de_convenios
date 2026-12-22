# SIAFI · Receita anulada, reclassificada e por banco (ETL até a carga)

Mesmo caminho da arrecadação (`docs/siafi_receita_arrecadada.md`): CSVs de período em `data/raw/siafi/` → bronze
(empilhado, com `arquivo_origem`) → silver (só tipa) → tabela no app `execucao`. Origem da regra:
`docs/bases qlikview.txt` (`//RECEITA ANULADA` l.4973, `//RECEITA RECLASSIFICADA` l.5127, `Arrecadada_Banco` l.4495).

| Fonte (chave = YAML = parquet = `partial`) | Arquivos | Model | Tabela |
|---|---|---|---|
| `siafi_receita_anulada` | `siafi_receita_anu_*.csv` | `SiafiReceitaAnulada` | `siafi_receita_anulada` |
| `siafi_receita_reclassificada` | `siafi_receita_recla_*.csv` | `SiafiReceitaReclassificada` | `siafi_receita_reclassificada` |
| `siafi_receita_banco` | `siafi_receita_banco_*.csv` | `SiafiReceitaBanco` | `siafi_receita_banco` |

## Conferência (silver × soma independente dos CSVs)

| Fonte | Linhas | Soma do valor |
|---|---|---|
| anu | 4.399 | −1.292.472.431,60 (negativo, como vem do SIAFI) |
| recla | 89 | 39.494.422,41 |
| banco | 15.201 | 42.364.183.987,05 |

A soma do **banco** é igual, centavo a centavo, ao total da arrecadação sem duplicidade (42,36 bi).

## O que mudou no motor: bloco `unificar:` (silver)

O layout dos CSVs muda de um período para outro, e o bronze empilhado ficaria com colunas meio vazias:

- **anu / recla**: até 2022 vêm `Classificacao Receita Origem|Rec Destino - Form/Desc` (+ código sem pontos);
  de 2023, `Classificacao Receita - Formatado/Descricao` e **sem** o código.
- **banco**: `Ano Exercicio` só em 2023+; `Classificacao Receita - Formatado` só em 2002-2017; e
  `Classificacao Receita` / `Classificação Receita` (com acento) normalizam para o mesmo nome.

`unificar: {destino: [outras]}` (em `core/transform/silver.py`, `_aplicar_unificar`) fica com o 1º valor não vazio
por linha e remove as outras; lista vazia junta colunas de mesmo nome normalizado. Nada com dado se perde; conflito
só gera ALERTA. É genérico (não depende da fonte).

## Pontos para a gold (a silver só tipa)

- **`nr_siafi` e `cd_tipo_siafi` de anu/recla vêm sem zeros à esquerda** (`336`, `5`), diferente da arrecadação e do
  banco (`0000336`... conferir, `05`). A junção por `siafi_uo` com o SIGCON exige `LPAD(nr_siafi, 7, '0')` e o mesmo
  tratamento do Tipo SIAFI. Não foi alterado na silver para não mexer no dado.
- `cd_classificacao_receita` é **nulo de 2023 em diante** em anu/recla (503 e 1 linhas); a gold deriva o tipo de
  receita de `cd_classificacao_receita_formatado` (tirando os pontos, `left(…, 2)`).
- **banco**: `cd_classificacao_receita` mistura o código sem pontos (até 2022) e o formato com pontos (2023+);
  `nr_ano_exercicio` é nulo até 2022.
- Valores de anulação vêm **negativos**. No QlikView entram na mesma tabela da arrecadação com `Aba`
  ('Anulado'/'Reclassificado'); como somar é decisão da gold, a silver guarda o sinal original.
- A regra do QlikView de excluir UOs (`5131`, `9801`…) fica na consulta, como na arrecadação. Nada é excluído.

## Carga

```powershell
python manage.py rodar_ingestao siafi_receita_anulada   # idem recla, banco
python manage.py rodar_silver   siafi_receita_anulada
python manage.py migrate execucao                    # 0003 (rename) e 0004 (3 tabelas novas)
python manage.py carregar_execucao --fonte siafi_receita_anulada
```
