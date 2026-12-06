from collections import defaultdict
import csv
import gzip
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "data.csv.gz"


def _leer_filas():
  with gzip.open(DATA_PATH, mode="rt", encoding="utf-8") as f:
    primera_linea = f.readline()
    delimitador = "\t" if "\t" in primera_linea else ","
    f.seek(0)
    lector = csv.reader(f, delimiter=delimitador)
    for i, fila in enumerate(lector):
      if not fila:
        continue
      if i == 0 and not fila[1].lstrip("-").isdigit():
        continue
      yield fila


def pregunta_07():
  letras_por_valor = defaultdict(list)
  for fila in _leer_filas():
    letras_por_valor[int(fila[1])].append(fila[0])
  return sorted(letras_por_valor.items())