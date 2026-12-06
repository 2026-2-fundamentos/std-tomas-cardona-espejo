from pathlib import Path
import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "tbl0.tsv"


def pregunta_02():
  """
    ¿Cuántas columnas tiene la tabla `data/tbl0.tsv`? Retorne la cantidad
    como un número entero.

    Ejemplo del formato de la respuesta:

        4
    """
  df = pd.read_csv(DATA_PATH, sep="\t")
  return int(df.shape[1])