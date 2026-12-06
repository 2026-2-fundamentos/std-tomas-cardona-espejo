from collections import defaultdict
import csv
import gzip


def pregunta_08():
  """
    Repita la pregunta 7, pero ahora cada lista de letras debe contener cada
    letra una sola vez y estar ordenada alfabéticamente. Retorne una lista de
    tuplas `(valor, letras)` ordenada por el valor.

    Ejemplo del formato de la respuesta:

        [(0, ["C"]), (1, ["B", "E"]), (2, ["A", "E"]), ...]
    """
  letras_por_valor = defaultdict(set)
  with gzip.open("data/data.csv.gz", mode="rt", encoding="utf-8") as f:
    primera_linea = f.readline()
    delimitador = "\t" if "\t" in primera_linea else ","
    f.seek(0)

    lector = csv.reader(f, delimiter=delimitador)
    next(lector)  # Salta el encabezado

    for fila in lector:
      if fila:
        letras_por_valor[int(fila[1])].add(fila[0])

  return [
      (valor, sorted(letras))
      for valor, letras in sorted(letras_por_valor.items())
  ]