"""Malha municipal de SP para os mapas (decisão 017).

Baixa a malha da API do IBGE uma vez para dados/brutos/ e a reaproveita.
Executar com: python -m src.malha [--atualizar]
"""

import logging
from urllib.parse import quote

import geopandas as gpd

from src import coleta, config

log = logging.getLogger(__name__)


def montar_url_malha() -> str:
    formato = quote("application/vnd.geo+json", safe="")
    return (
        f"{config.URL_MALHAS}/estados/{config.CODIGO_UF_SP}"
        f"?formato={formato}&intrarregiao=municipio&qualidade={config.QUALIDADE_MALHA}"
    )


def baixar_malha() -> None:
    url = montar_url_malha()
    conteudo = coleta.baixar(url)
    geojson = coleta.ler_json(conteudo, url)
    if not geojson.get("features"):
        raise RuntimeError(f"A API de malhas não devolveu municípios: {url}")
    destino = config.DIR_BRUTOS / config.ARQUIVO_MALHA
    destino.write_bytes(conteudo)
    log.info("Malha: %d municípios em %s | %s", len(geojson["features"]), destino.name, url)


def carregar_malha(atualizar: bool = False) -> gpd.GeoDataFrame:
    caminho = config.DIR_BRUTOS / config.ARQUIVO_MALHA
    if atualizar or not caminho.exists():
        baixar_malha()
    malha = gpd.read_file(caminho).rename(columns={"codarea": "cod_municipio"})
    return malha[["cod_municipio", "geometry"]]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    malha = carregar_malha(atualizar=coleta.ler_argumentos("Baixa a malha municipal de SP.").atualizar)
    log.info("Malha carregada: %d municípios, CRS %s", len(malha), malha.crs)
