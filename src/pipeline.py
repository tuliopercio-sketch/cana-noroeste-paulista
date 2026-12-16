"""Executa o pipeline inteiro: python -m src.pipeline [--atualizar]

Sem --atualizar, a coleta reaproveita os arquivos de dados/brutos/.
"""

import logging

from src import banco, coleta, limpeza


def executar(atualizar: bool = False) -> None:
    coleta.executar(atualizar=atualizar)
    limpeza.executar()
    banco.executar()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    executar(atualizar=coleta.ler_argumentos("Executa coleta, limpeza e carga no banco.").atualizar)
