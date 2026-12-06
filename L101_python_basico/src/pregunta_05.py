from collections import defaultdict
import csv
import gzip


def pregunta_05():
  """
    Para cada letra de la primera columna (`letter`), encuentre el valor
    máximo y el valor mínimo de la segunda columna (`value`). Retorne una lista
    de tuplas `(letra, máximo, mínimo)` ordenada alfabéticamente por la letra.

    Ejemplo del formato de la respuesta:

        [("A", 9, 2), ("B", 9, 1), ...]
    """
  valores_por_letra = defaultdict(list)
  with gzip.open("data/data.csv.gz", mode="rt", encoding="utf-8") as f:
    primera_linea = f.readline()
    delimitador = "\t" if "\t" in primera_linea else ","
    f.seek(0)

    lector = csv.reader(f, delimiter=delimitador)
    next(lector)  # Salta el encabezado

    for fila in lector:
      if fila:
        valores_por_letra[fila[0]].append(int(fila[1]))

  return [
      (letra, max(valores), min(valores))
      for letra, valores in sorted(valores_por_letra.items())
  ]