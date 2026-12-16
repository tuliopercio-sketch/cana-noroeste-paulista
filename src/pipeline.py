"""Executa o pipeline inteiro: python -m src.pipeline"""

import logging

from src import coleta, limpeza


def executar() -> None:
    coleta.executar()
    limpeza.executar()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    executar()
