"""
Exceções conhecidas da Execução Estadual (SIAFI), transformadas em limites.

Regra (a mesma do SIGCON): um teste com `limite` falha em ALERTA enquanto o número de
violações for menor ou igual ao limite, e em ERRO quando passar dele. Os limites NÃO
aprovam o dado: dizem "este defeito da fonte já existe". Se a contagem subir, é defeito
novo e bloqueia. Medidos no banco/silver em 2026-12-22. A regra que os usa mora em
core/validacao/limites.py; o registro humano, em docs/qualidade_dados.md.
"""

LIMITES_CONHECIDOS = {
    # Empenhos registrados nos primeiros dias de janeiro do exercício seguinte (ids 506982,
    # 506983, 518228, 896211 da siafi_despesa).
    "despesa_data_fora_do_ano_empenho": 4,
    # Restos a pagar: data do documento em ano diferente do ano do empenho de origem.
    "rp_data_fora_do_ano_origem": 435,
    # Restos a pagar: pago não processado maior que o inscrito não processado.
    "rp_pago_maior_que_inscrito": 2,
}
