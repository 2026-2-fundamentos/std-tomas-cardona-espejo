from pathlib import Path
import re
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "solicitudes_de_credito.csv.gz"
OUTPUT_PATH = BASE_DIR / "submission" / "solicitudes_de_credito.csv"

EXPECTED_COLUMNS = [
    "sexo",
    "tipo_de_emprendimiento",
    "idea_negocio",
    "barrio",
    "estrato",
    "comuna_ciudadano",
    "fecha_de_beneficio",
    "monto_del_credito",
    "línea_credito",
]


def _clean_text(series: pd.Series) -> pd.Series:
  return (
      series.astype("string")
      .str.lower()
      .str.replace(r"[_-]+", " ", regex=True)
      .str.replace(r"\s+", " ", regex=True)
      .str.strip()
  )


def _clean_date(series: pd.Series) -> pd.Series:
  s = series.astype("string").str.strip()
  d1 = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
  d2 = pd.to_datetime(s, format="%Y/%m/%d", errors="coerce")
  d3 = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
  parsed = d1.fillna(d2).fillna(d3)
  return parsed.dt.strftime("%Y-%m-%d")


def _clean_amount(series: pd.Series) -> pd.Series:
  cleaned = (
      series.astype("string")
      .str.replace("$", "", regex=False)
      .str.replace(",", "", regex=False)
      .str.strip()
  )
  return pd.to_numeric(cleaned, errors="coerce").astype("Int64")


def pregunta_01():
  """
    El archivo `data/solicitudes_de_credito.csv.gz` contiene las solicitudes de
    un programa de crédito, pero llegó sucio: tiene una columna de índice que
    no pertenece a los datos, registros duplicados, registros incompletos y
    valores que representan lo mismo escritos de formas distintas en los
    campos de texto, las fechas, el estrato y el monto.

    Su tarea es limpiarlo y guardar el resultado en
    `submission/solicitudes_de_credito.csv`, usando punto y coma (`;`) como
    separador y sin el índice de Pandas.

    El archivo limpio debe cumplir lo siguiente:

- Contiene solamente las nueve columnas `sexo`, `tipo_de_emprendimiento`,
      `idea_negocio`, `barrio`, `estrato`, `comuna_ciudadano`,
      `fecha_de_beneficio`, `monto_del_credito` y `línea_credito`, en ese
      orden.
- Los campos de texto están en minúsculas y sus palabras separadas por
      espacios.
- `estrato` y `monto_del_credito` son números enteros, sin símbolos ni
      separadores de miles.
- Todas las fechas de `fecha_de_beneficio` usan un mismo formato, por
      ejemplo `AAAA-MM-DD`.
- No hay registros incompletos. La única excepción es
      `comuna_ciudadano`: sus valores faltantes son parte de los datos
      originales y deben conservarse.
- No hay registros duplicados.

    Ejemplo del formato del archivo:

        sexo;tipo_de_emprendimiento;idea_negocio;barrio;estrato;...
        femenino;comercio;almacen de ropa en;los cerros el vergel;2;...
        ...
    """
  df = pd.read_csv(DATA_PATH, sep=";", compression="gzip", index_col=0)

  # Garantizar solo las columnas esperadas en el orden solicitado
  df = df[EXPECTED_COLUMNS].copy()

  # 1. Eliminar registros incompletos excepto en comuna_ciudadano
  required_non_null = [c for c in EXPECTED_COLUMNS if c != "comuna_ciudadano"]
  df = df.dropna(subset=required_non_null)

  # 2. Normalizar campos de texto
  text_cols = [
      "sexo",
      "tipo_de_emprendimiento",
      "idea_negocio",
      "barrio",
      "línea_credito",
  ]
  for col in text_cols:
    df[col] = _clean_text(df[col])

  # 3. Normalizar columnas numéricas y fechas
  df["estrato"] = pd.to_numeric(df["estrato"], errors="coerce").astype("Int64")
  df["comuna_ciudadano"] = pd.to_numeric(
      df["comuna_ciudadano"], errors="coerce"
  ).astype("Int64")
  df["fecha_de_beneficio"] = _clean_date(df["fecha_de_beneficio"])
  df["monto_del_credito"] = _clean_amount(df["monto_del_credito"])

  # Verificar que no hayan quedado nulos tras el parseo en las columnas obligatorias
  df = df.dropna(subset=required_non_null)

  # 4. Eliminar registros duplicados después de normalizar
  df = df.drop_duplicates().reset_index(drop=True)

  OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
  df.to_csv(OUTPUT_PATH, sep=";", index=False)