"""Estilo único dos gráficos do projeto e funções de acabamento.

Uso nos notebooks:
    fig, ax = graficos.novo_grafico()
    ...desenho...
    graficos.finalizar(fig, "Título que diz a conclusão")
    graficos.salvar(fig, "01_nome_da_figura")
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator

from src import config

DIR_FIGURAS = config.RAIZ / "relatorios" / "figuras"

# Source Sans 3 é a fonte padrão do Streamlit. Os arquivos vão junto com o
# código para que figuras e dashboard usem a mesma fonte em qualquer sistema;
# sem eles, o Linux do Streamlit Cloud cairia na DejaVu Sans (decisão 020).
DIR_FONTES = Path(__file__).parent / "fontes"
FONTE = "Source Sans 3"
for _arquivo in sorted(DIR_FONTES.glob("*.ttf")):
    font_manager.fontManager.addfont(_arquivo)

# Paleta de referência validada para daltonismo: os três primeiros tons
# categóricos são distinguíveis entre si em qualquer combinação. A cor segue a
# entidade: a região é sempre azul; versões de sensibilidade usam laranja e
# verde-água; o restante do estado, que é só contexto, fica em cinza.
CORES = {
    "regiao": "#257de0",
    "versao_2": "#f47230",
    "versao_3": "#00b894",
    "contexto": "#9c9c9c",
    "aumento": "#257de0",
    "queda": "#ec4647",
    "texto": "#191919",
    "texto_secundario": "#666666",
    "grade": "#e7e7e7",
    "eixo": "#c2c2c2",
    "fundo_neutro": "#efefef",
    "sem_dado": "#c9c9c9",
}

# Rampa sequencial de um só tom (azul, claro para escuro) em cinco degraus
# igualmente espaçados, para mapas de classes.
RAMPA_AZUL = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]

PASSOS_MARCAS = [1, 2, 5, 10]
FONTE_PAM = "Fonte: IBGE/PAM, tabela 1612. Elaboração própria."
TAMANHO = (8.0, 4.6)


def aplicar_estilo() -> None:
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [FONTE, "DejaVu Sans"],
            "font.size": 10,
            "text.color": CORES["texto"],
            "axes.labelcolor": CORES["texto_secundario"],
            "axes.titlesize": 10,
            "axes.titlelocation": "left",
            "axes.titlecolor": CORES["texto_secundario"],
            "axes.edgecolor": CORES["eixo"],
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "axes.axisbelow": True,
            "axes.prop_cycle": mpl.cycler(
                color=[CORES["regiao"], CORES["versao_2"], CORES["versao_3"]]
            ),
            "grid.color": CORES["grade"],
            "grid.linewidth": 0.6,
            "xtick.color": CORES["texto_secundario"],
            "ytick.color": CORES["texto_secundario"],
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            # Afasta os anos do eixo x do "0" do eixo y, que dividem o canto.
            "xtick.major.pad": 10,
            "lines.linewidth": 2,
            "legend.frameon": False,
            "legend.fontsize": 9,
            "figure.figsize": TAMANHO,
            "figure.dpi": 100,
            "figure.facecolor": "white",
            "savefig.dpi": 200,
            "savefig.facecolor": "white",
        }
    )


def novo_grafico(nrows: int = 1, ncols: int = 1, **kwargs) -> tuple[Figure, Axes]:
    aplicar_estilo()
    return plt.subplots(nrows, ncols, layout="constrained", **kwargs)


def formatar_numero(valor: float, casas: int = 0) -> str:
    """Formata no padrão brasileiro: 1.234,5."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def formatar_tabela(tabela: pd.DataFrame, casas: dict[str, int]) -> pd.DataFrame:
    """Cópia da tabela com os números no padrão brasileiro, só para exibição."""
    exibida = tabela.copy()
    for coluna, n in casas.items():
        exibida[coluna] = exibida[coluna].map(
            lambda valor: "" if pd.isna(valor) else formatar_numero(valor, n)
        )
    return exibida


def eixo_y_desde_zero(ax: Axes) -> None:
    """Eixo y de zero até a primeira marca igual ou acima do maior valor.

    Com o limite automático, a última marca pode ficar abaixo do topo da
    série (800 mil ha para uma série que chega a 956), e a linha parece sair
    do gráfico. Aqui o topo do eixo é sempre uma marca com rótulo.
    """
    maximo = max(np.nanmax(linha.get_ydata(), initial=0) for linha in ax.get_lines())
    if maximo <= 0:
        # Série toda zero (um município sem cana no intervalo): eixo de 0 a 1.
        maximo = 1
    # Sem o passo 2,5, que com rótulos sem casas decimais vira "2", "5", "8".
    localizador = MaxNLocator(nbins="auto", steps=PASSOS_MARCAS)
    localizador.set_axis(ax.yaxis)
    marcas = localizador.tick_values(0, maximo)
    topo = min(marca for marca in marcas if marca >= maximo)
    ax.set_ylim(0, topo)
    ax.set_yticks([marca for marca in marcas if 0 <= marca <= topo])


def eixo_x_anos(ax: Axes) -> None:
    # Em intervalos curtos, o localizador automático põe marcas em meio ano.
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, steps=PASSOS_MARCAS))


def eixo_brasileiro(ax: Axes, eixo: str = "y", casas: int = 0) -> None:
    formatador = FuncFormatter(lambda valor, _: formatar_numero(valor, casas))
    (ax.yaxis if eixo == "y" else ax.xaxis).set_major_formatter(formatador)


def finalizar(fig: Figure, titulo: str, fonte: str = FONTE_PAM) -> None:
    """Título com a conclusão no topo e a fonte no rodapé, alinhados à esquerda."""
    fig.suptitle(titulo, x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.supxlabel(fonte, x=0.01, ha="left", fontsize=8, color=CORES["texto_secundario"])


def salvar(fig: Figure, nome: str) -> Path:
    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    caminho = DIR_FIGURAS / f"{nome}.png"
    fig.savefig(caminho, bbox_inches="tight", pad_inches=0.15)
    return caminho
