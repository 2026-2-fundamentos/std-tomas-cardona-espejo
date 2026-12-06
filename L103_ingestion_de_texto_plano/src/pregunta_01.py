from pathlib import Path
import re
import pandas as pd

DATA_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "clusters_report.txt"
)


def pregunta_01():
  """
    El archivo `data/clusters_report.txt` es un reporte de clústeres de
    palabras clave pensado para ser leído por una persona, no por un programa:
    los encabezados ocupan varias líneas, las columnas están alineadas con
    espacios y la lista de palabras clave de un clúster continúa en las líneas
    siguientes.

    Su tarea es convertir ese reporte en un DataFrame de Pandas con una fila
    por clúster y las columnas:

- `cluster`: número del clúster, como entero.
- `cantidad_de_palabras_clave`: como entero.
- `porcentaje_de_palabras_clave`: como número decimal; por ejemplo, el
      texto `15,9 %` debe quedar como `15.9`.
- `principales_palabras_clave`: todas las palabras clave del clúster en un
      solo texto, separadas por una coma y un único espacio.

    Retorne el DataFrame.

    Ejemplo del formato de la respuesta (se omite la última columna):

           cluster  cantidad_de_palabras_clave  porcentaje_de_palabras_clave
        0        1                         105                          15.9
        1        2                         102                          15.4
        ...
    """
  lines = DATA_PATH.read_text(encoding="utf-8").splitlines()[4:]

  records = []
  current = None
  header_pattern = re.compile(r"^\s*(\d+)\s+(\d+)\s+(\d+,\d+)\s*%\s+(.*)$")

  for line in lines:
    if not line.strip():
      continue
    match = header_pattern.match(line)
    if match:
      if current is not None:
        records.append(current)
      current = {
          "cluster": int(match.group(1)),
          "cantidad_de_palabras_clave": int(match.group(2)),
          "porcentaje_de_palabras_clave": float(
              match.group(3).replace(",", ".")
          ),
          "keywords": [match.group(4)],
      }
    elif current is not None:
      current["keywords"].append(line)

  if current is not None:
    records.append(current)

  for record in records:
    joined = " ".join(record.pop("keywords"))
    cleaned = re.sub(r"\s+", " ", joined).strip().rstrip(".")
    record["principales_palabras_clave"] = ", ".join(
        part.strip() for part in cleaned.split(",")
    )

  return pd.DataFrame(records)