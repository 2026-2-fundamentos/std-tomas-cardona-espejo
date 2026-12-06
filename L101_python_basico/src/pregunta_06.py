from collections import defaultdict
import csv
import gzip


def pregunta_06():
  """
    La quinta columna (`metrics`) contiene pares `clave:valor` separados por
    comas. Para cada clave, encuentre el valor mínimo y el valor máximo que
    aparecen en todo el archivo. Retorne una lista de tuplas
    `(clave, mínimo, máximo)` ordenada alfabéticamente por la clave.

    Observe que el orden es mínimo y luego máximo, al contrario de la
    pregunta 5.

    Ejemplo del formato de la respuesta:

        [("aaa", 1, 9), ("bbb", 1, 9), ...]
    """
  valores_por_clave = defaultdict(list)
  with gzip.open("data/data.csv.gz", mode="rt", encoding="utf-8") as f:
    primera_linea = f.readline()
    delimitador = "\t" if "\t" in primera_linea else ","
    f.seek(0)

    lector = csv.reader(f, delimiter=delimitador)
    next(lector)  # Salta el encabezado

    for fila in lector:
      if fila and fila[4]:
        for par in fila[4].split(","):
          clave, valor = par.split(":")
          valores_por_clave[clave].append(int(valor))

  return [
      (clave, min(valores), max(valores))
      for clave, valores in sorted(valores_por_clave.items())
  ]