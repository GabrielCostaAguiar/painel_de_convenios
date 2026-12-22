"""
Filtros e montagem das telas da Execução Estadual — mesmo desenho do SIGCON.

Cada sub-aba declara só `colunas` (rótulo), `campos` (atributo do objeto, na
mesma ordem) e `larguras`; `execucao_render` monta a tabela e `execucao_exportar`
gera CSV/XLSX com os MESMOS campos. O formato da célula sai do prefixo do campo:
vl_ → valor, dt_ → data, fl_ → Sim/Não.
"""

import csv
import logging

from django.core.paginator import Paginator
from django.shortcuts import render
from django.urls import reverse

from apps.execucao.services import SPEC_FILTROS, get_opcoes_filtros
from core.web import (
    calcular_totais,
    cards_totais,
    exportar_xlsx,
    filtros_ativos,
    formatar_celula,
    ler_filtros,
    paginas_visiveis,
    resposta_csv,
)

from ._subabas import SUBABAS

logger = logging.getLogger(__name__)

TITULO_SECAO = "Execução Estadual"


def ler_filtros_execucao(get_params):
    """Filtros da tela, lidos da querystring (tela e export leem os mesmos)."""
    return ler_filtros(get_params, SPEC_FILTROS)


def execucao_render(request, qs, colunas, campos, titulo, secao_sub, larguras=None, **kwargs):
    """
    Pagina `qs` e renderiza execucao/execucao_generico.html.

    secao_sub — marca a sub-aba ativa e é o prefixo das rotas de export.
    """
    if len(campos) != len(colunas):
        raise ValueError(f"'{secao_sub}': {len(campos)} campos para {len(colunas)} colunas")
    if larguras is not None and len(larguras) != len(colunas):
        logger.warning(
            "larguras (%d) != colunas (%d) na sub-aba '%s'", len(larguras), len(colunas), secao_sub,
        )
        larguras = None

    totais = calcular_totais(qs, campos)  # sobre TODO o filtrado, antes do Paginator

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    objetos = list(page_obj.object_list)
    linhas = [[formatar_celula(c, getattr(obj, c, None)) for c in campos] for obj in objetos]

    params = request.GET.copy()
    params.pop("page", None)
    contexto = {
        "titulo": titulo,
        "colunas": colunas,
        "linhas": linhas,
        "larguras": larguras,
        "largura_total": sum(larguras) if larguras else None,
        "colunas_numericas": [i for i, c in enumerate(campos) if c.startswith("vl_")],
        "totais": totais,
        "totais_cards": cards_totais(totais, colunas, campos),
        "filtros_ativos": filtros_ativos(request.GET),
        "page_obj": page_obj,
        "total": paginator.count,
        "querystring": params.urlencode(),
        "visible_pages": paginas_visiveis(page_obj),
        "f": ler_filtros_execucao(request.GET),
        "url_limpar": request.path,
        **get_opcoes_filtros(),
        "url_export_xlsx": reverse(f"execucao:{secao_sub}_export_xlsx"),
        "url_export_csv": reverse(f"execucao:{secao_sub}_export_csv"),
        "secao_ativa": "execucao",
        "secao_sub": secao_sub,
        "subabas": SUBABAS,
    }
    contexto.update(kwargs)
    return render(request, "execucao/execucao_generico.html", contexto)


def execucao_em_construcao(request, titulo, secao_sub):
    """Sub-aba ainda sem fonte/gold: mantém o cabeçalho e as sub-abas."""
    return render(request, "execucao/execucao_em_construcao.html", {
        "titulo": titulo,
        "secao_ativa": "execucao",
        "secao_sub": secao_sub,
        "subabas": SUBABAS,
    })


def execucao_exportar(objetos, colunas, campos, nome, formato):
    """
    Gera o arquivo da sub-aba. CSV: data em ISO e valor puro; XLSX: tipos nativos
    (data e número), para o Excel poder ordenar e somar.
    """
    objetos = list(objetos)

    if formato == "xlsx":
        linhas = [[getattr(o, c, None) for c in campos] for o in objetos]
        return exportar_xlsx(linhas, colunas, nome)

    response = resposta_csv(nome)
    writer = csv.writer(response, delimiter=";")
    writer.writerow(colunas)
    for obj in objetos:
        writer.writerow([
            "" if v is None else (v.isoformat() if hasattr(v, "isoformat") else v)
            for v in (getattr(obj, c, None) for c in campos)
        ])
    return response
