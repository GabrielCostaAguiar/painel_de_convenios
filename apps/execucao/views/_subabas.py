"""
Sub-abas da Execução Estadual: (chave, rótulo, nome da rota).

A chave é também o `secao_sub` das views (marca a sub-aba ativa) e, nas telas
com dados, o prefixo das rotas de export (execucao:<chave>_export_xlsx).
Só a Arrecadação tem tela; as demais mostram "Em desenvolvimento" até a fonte
ser ingerida e a gold criada.
"""

SUBABAS = (
    ("arrecadacao", "Arrecadação", "execucao:execucao"),
    ("execucao_siafi", "Execução (SIAFI)", "execucao:execucao_siafi"),
    ("execucao_pcasp", "Execução (PCASP)", "execucao:execucao_pcasp"),
    ("credito_cota", "Crédito e Cota", "execucao:credito_cota"),
    ("controle_contrapartida", "Controle Contrapartida", "execucao:controle_contrapartida"),
    ("conta_bancaria_receita", "Conta Bancária (Receita)", "execucao:conta_bancaria_receita"),
    ("saldo_conta_bancaria_pcasp", "Saldo Conta Bancária (PCASP)", "execucao:saldo_conta_bancaria_pcasp"),
    ("estimativa_receita", "Estimativa Receita", "execucao:estimativa_receita"),
    ("portal_compras_siad", "Portal de Compras (SIAD)", "execucao:portal_compras_siad"),
)
