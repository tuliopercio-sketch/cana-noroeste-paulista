"""Etapa 1: baixa os dados brutos e grava em dados/brutos/ sem alteração.

Executar com: python -m src.coleta
"""

import json
import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from src import config

log = logging.getLogger(__name__)


@dataclass
class RegistroColeta:
    fonte: str
    url: str
    arquivo: str
    linhas: int


def baixar(url: str) -> bytes:
    try:
        resposta = requests.get(url, timeout=config.TIMEOUT_SEGUNDOS)
        resposta.raise_for_status()
    except requests.Timeout as erro:
        raise RuntimeError(
            f"A API não respondeu em {config.TIMEOUT_SEGUNDOS} s: {url}"
        ) from erro
    except requests.RequestException as erro:
        raise RuntimeError(f"Falha ao consultar {url}: {erro}") from erro
    return resposta.content


def ler_json(conteudo: bytes, url: str) -> list | dict:
    # O SIDRA responde erros de parâmetro com HTTP 200 e texto puro,
    # então a falha só aparece ao interpretar o corpo.
    try:
        return json.loads(conteudo)
    except json.JSONDecodeError as erro:
        trecho = conteudo[:300].decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Resposta não é JSON válido em {url}. Início da resposta: {trecho!r}"
        ) from erro


def blocos_de_anos(inicio: int, fim: int, tamanho: int) -> list[list[int]]:
    anos = list(range(inicio, fim + 1))
    return [anos[i : i + tamanho] for i in range(0, len(anos), tamanho)]


def montar_url_pam(anos: list[int]) -> str:
    variaveis = ",".join(str(v) for v in config.VARIAVEIS_PAM.values())
    periodos = ",".join(str(a) for a in anos)
    return (
        f"{config.URL_SIDRA}/t/{config.TABELA_PAM}"
        f"/{config.NIVEL_MUNICIPIO}/in%20{config.NIVEL_UF}%20{config.CODIGO_UF_SP}"
        f"/v/{variaveis}/p/{periodos}"
        f"/c{config.CLASSIFICACAO_PRODUTO}/{config.CATEGORIA_CANA}"
    )


def sidra_para_dataframe(registros: list[dict]) -> pd.DataFrame:
    # O primeiro registro do SIDRA é o cabeçalho com os nomes legíveis das colunas.
    cabecalho, *linhas = registros
    return pd.DataFrame(linhas, dtype=str).rename(columns=cabecalho)


def coletar_pam(destino: Path) -> list[RegistroColeta]:
    registros_coleta = []
    partes = []
    for anos in blocos_de_anos(
        config.ANO_INICIAL, config.ANO_FINAL, config.ANOS_POR_BLOCO
    ):
        url = montar_url_pam(anos)
        conteudo = baixar(url)
        tabela = sidra_para_dataframe(ler_json(conteudo, url))

        nome_json = f"pam_1612_cana_sp_{anos[0]}_{anos[-1]}.json"
        (destino / nome_json).write_bytes(conteudo)
        log.info("PAM %s-%s: %d linhas | %s", anos[0], anos[-1], len(tabela), url)

        registros_coleta.append(
            RegistroColeta("SIDRA 1612", url, nome_json, len(tabela))
        )
        partes.append(tabela)

    pam = pd.concat(partes, ignore_index=True)
    nome_csv = config.ARQUIVO_PAM_BRUTO
    pam.to_csv(destino / nome_csv, index=False, encoding="utf-8")
    log.info("PAM consolidada: %d linhas em %s", len(pam), nome_csv)
    return registros_coleta


def coletar_localidades(destino: Path) -> list[RegistroColeta]:
    url = f"{config.URL_LOCALIDADES}/estados/{config.CODIGO_UF_SP}/municipios"
    conteudo = baixar(url)
    municipios = pd.json_normalize(ler_json(conteudo, url))

    nome_json = "localidades_municipios_sp.json"
    (destino / nome_json).write_bytes(conteudo)
    municipios.to_csv(destino / config.ARQUIVO_LOCALIDADES_BRUTO, index=False, encoding="utf-8")
    log.info("Localidades: %d municípios | %s", len(municipios), url)
    return [RegistroColeta("IBGE Localidades", url, nome_json, len(municipios))]


def escrever_leiame(destino: Path, registros: list[RegistroColeta], dia: date) -> None:
    linhas = [
        "# Dados brutos",
        "",
        f"Coleta realizada em {dia.isoformat()} por `python -m src.coleta`.",
        "Os arquivos estão como a API entregou e não devem ser editados.",
        "Os CSVs reúnem os JSONs com os nomes de coluna fornecidos pela própria API.",
        "",
        "| Fonte | Arquivo | Linhas | URL |",
        "|---|---|---|---|",
    ]
    linhas += [f"| {r.fonte} | {r.arquivo} | {r.linhas} | {r.url} |" for r in registros]
    (destino / "LEIAME.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")


def executar() -> None:
    destino = config.DIR_BRUTOS
    destino.mkdir(parents=True, exist_ok=True)
    hoje = date.today()
    log.info("Início da coleta em %s", hoje.isoformat())

    registros = coletar_pam(destino) + coletar_localidades(destino)
    escrever_leiame(destino, registros, hoje)
    log.info("Coleta concluída: %d arquivos JSON gravados", len(registros))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    executar()
