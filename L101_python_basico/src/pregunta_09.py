from collections import Counter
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


def pregunta_09():
  conteo_claves = Counter()
  for fila in _leer_filas():
    if fila[4]:
      for par in fila[4].split(","):
        clave, _ = par.split(":")
        conteo_claves[clave] += 1
  return dict(sorted(conteo_claves.items()))