"""
Rotas da aba Execução Estadual.

Incluídas na raiz em config/urls.py: o caminho /execucao/ já existia antes
desta divisão em apps e não pode mudar. A raiz da aba é a Arrecadação.
"""

from django.urls import path

from . import views

app_name = "execucao"

urlpatterns = [
    # Arrecadação — raiz da aba
    path("execucao/",                              views.execucao,                       name="execucao"),
    path("execucao/arrecadacao/export.csv",        views.arrecadacao_export_csv,         name="arrecadacao_export_csv"),
    path("execucao/arrecadacao/export.xlsx",       views.arrecadacao_export_xlsx,        name="arrecadacao_export_xlsx"),

    # Sub-abas em desenvolvimento
    path("execucao/execucao_siafi/",               views.execucao_siafi,                 name="execucao_siafi"),
    path("execucao/execucao_pcasp/",               views.execucao_pcasp,                 name="execucao_pcasp"),
    path("execucao/credito_cota/",                 views.credito_cota,                   name="credito_cota"),
    path("execucao/controle_contrapartida/",       views.controle_contrapartida,         name="controle_contrapartida"),
    path("execucao/conta_bancaria_receita/",       views.conta_bancaria_receita,         name="conta_bancaria_receita"),
    path("execucao/saldo_conta_bancaria_pcasp/",   views.saldo_conta_bancaria_pcasp,     name="saldo_conta_bancaria_pcasp"),
    path("execucao/estimativa_receita/",           views.estimativa_receita,             name="estimativa_receita"),
    path("execucao/portal_compras_siad/",          views.portal_compras_siad,            name="portal_compras_siad"),
]
