-- gold.vw_receita_arrecadada
-- grão: 1 linha por lançamento de arrecadação (sem chave natural) | id = ROW_NUMBER() sobre o id da fonte
-- fontes: siafi_receita_arrecadada, sigcon_tabela_uo | tela: execucao › Arrecadação
-- validação: SELECT COUNT(*), COUNT(DISTINCT id) FROM gold.vw_receita_arrecadada;  -- esperado: n = n
--   conferência de perda: SELECT COUNT(*) FROM siafi_receita_arrecadada;  -- esperado: igual à gold (nada sai)
--
-- Todas as linhas da fonte entram: a gold não descarta nada. UOs não operacionais (UOS_EXCLUIR, em
-- core/transform/chaves.py) ficam marcadas em fl_uo_excluida; a tela que não as quer filtra por ela
-- (o QlikView as removia com `not match(UO, ...)`).
--
-- Cálculos e de-paras (a silver só tipa):
--   cd_tipo_receita = 2 primeiros dígitos de cd_classificacao_receita (QlikView: left(Classificação Receita, 2));
--     ds_tipo_receita = de-para Mapareceita do QlikView (13 Rendimento, 17 Receita Corrente, 19 Restituição,
--     24 Receita de Capital; core/referencia/tipos_receita.csv) + 29 Receita de Capital (receita de capital
--     do rompimento da barragem de Brumadinho; acrescentado em 21/12/2026). Código fora do mapa fica com ds NULL.
--   ds_tipo_siafi = mapa único de Tipo SIAFI (core/referencia/tipos_siafi.csv).
--   nr_siafi mantém os zeros à esquerda (7 caracteres), igual ao SIGCON; não há conversão numérica.
-- Sem junção 1:N: a única junção é com o nome da UO, que vem de uma CTE de 1 linha por UO (sem fan-out).

CREATE OR REPLACE VIEW gold.vw_receita_arrecadada AS
WITH uo AS (
    -- nome da UO no exercício mais recente (sigcon_tabela_uo tem 1 linha por UO × ano)
    SELECT DISTINCT ON (cd_uo) cd_uo,
        nm_uo
    FROM sigcon_tabela_uo
    ORDER BY cd_uo, nr_ano_exercicio DESC
),
tipo_siafi (cd_tipo_siafi, ds_tipo_siafi) AS (
    VALUES ('04', 'Contrato'),
        ('05', 'Convênio de Entrada'),
        ('08', 'Portaria'),
        ('11', 'Acordo/Ajuste'),
        ('15', 'Transferência Especial'),
        ('17', 'Transferência Especial')
),
tipo_receita (cd_tipo_receita, ds_tipo_receita) AS (
    VALUES ('13', 'Rendimento'),
        ('17', 'Receita Corrente'),
        ('19', 'Restituição'),
        ('24', 'Receita de Capital'),
        ('29', 'Receita de Capital')
)
SELECT ROW_NUMBER() OVER (ORDER BY r.id) AS id,
    r.siafi_uo,
    r.cd_uo,
    uo.nm_uo,
    r.cd_tipo_siafi,
    ts.ds_tipo_siafi,
    r.nr_siafi,
    r.nr_ano_exercicio,
    r.cd_classificacao_receita,
    r.cd_classificacao_receita_formatado,
    LEFT(r.cd_classificacao_receita, 2) AS cd_tipo_receita,
    tr.ds_tipo_receita,
    r.cd_fonte_recurso,
    r.vl_arrecadado_liquido,
    r.ds_classificacao_receita,
    r.dt_arrecadacao,
    COALESCE(r.cd_uo IN ('5131', '9801', '4611', '4441', '4451', '2361',
                         '4121', '1041', '1031', '1051', '4031'), FALSE) AS fl_uo_excluida,
    r.nm_arquivo_origem,
    -- por último de propósito: CREATE OR REPLACE VIEW só aceita coluna nova no fim da lista
    CASE WHEN uo.nm_uo IS NULL THEN r.cd_uo ELSE r.cd_uo || ' - ' || uo.nm_uo END AS ds_uo
FROM siafi_receita_arrecadada r
LEFT JOIN uo ON uo.cd_uo = r.cd_uo
LEFT JOIN tipo_siafi ts ON ts.cd_tipo_siafi = LPAD(r.cd_tipo_siafi, 2, '0')
LEFT JOIN tipo_receita tr ON tr.cd_tipo_receita = LEFT(r.cd_classificacao_receita, 2)
;

-- ---------------------------------------------------------------------
-- Validação (só SELECT). Esperado indicado em cada item.
-- ---------------------------------------------------------------------
-- 1. grão preservado: linhas = ids
SELECT COUNT(*) AS linhas, COUNT(DISTINCT id) AS ids
FROM gold.vw_receita_arrecadada;

-- 2. conferência de perda: esperado fora_da_gold = 0
SELECT (SELECT COUNT(*) FROM siafi_receita_arrecadada) AS linhas_fonte,
    (SELECT COUNT(*) FROM gold.vw_receita_arrecadada) AS linhas_gold,
    (SELECT COUNT(*) FROM siafi_receita_arrecadada)
    - (SELECT COUNT(*) FROM gold.vw_receita_arrecadada) AS fora_da_gold;

-- 3. valor: gold = fonte (esperado: dif = 0)
SELECT (SELECT SUM(vl_arrecadado_liquido) FROM gold.vw_receita_arrecadada)
    - (SELECT SUM(vl_arrecadado_liquido) FROM siafi_receita_arrecadada) AS dif_valor;

-- 4. preenchimento dos de-paras; informativo
SELECT COUNT(*) FILTER (WHERE nm_uo IS NULL) AS sem_nm_uo,
    COUNT(*) FILTER (WHERE ds_tipo_siafi IS NULL) AS sem_ds_tipo_siafi,
    COUNT(*) FILTER (WHERE ds_tipo_receita IS NULL) AS sem_ds_tipo_receita,
    COUNT(*) FILTER (WHERE fl_uo_excluida) AS uo_excluida
FROM gold.vw_receita_arrecadada;

-- 5. códigos de tipo de receita fora do mapa; informativo
SELECT cd_tipo_receita, COUNT(*) AS linhas, SUM(vl_arrecadado_liquido) AS valor
FROM gold.vw_receita_arrecadada
WHERE ds_tipo_receita IS NULL
GROUP BY cd_tipo_receita
ORDER BY cd_tipo_receita;
