import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "insurance.csv.gz"
REPORT_PATH = BASE_DIR / "submission" / "privacy_report.json"
PUBLISHED_PATH = BASE_DIR / "submission" / "insurance_published.csv"

K_THRESHOLD = 5
ORIGINAL_QIS = ["age", "sex", "bmi", "children", "region"]

SCHEMES = {
    "with_children": [
        "age_group",
        "sex",
        "bmi_group",
        "children_group",
        "region",
    ],
    "without_children": [
        "age_group",
        "sex",
        "bmi_group",
        "region",
    ],
}


def _generalize_age(age: pd.Series) -> pd.Series:
  return pd.cut(
      age,
      bins=[17, 29, 39, 49, 64],
      labels=["18-29", "30-39", "40-49", "50-64"],
  ).astype(str)


def _generalize_bmi(bmi: pd.Series) -> pd.Series:
  return pd.cut(
      bmi,
      bins=[float("-inf"), 18.5, 25.0, 30.0, float("inf")],
      right=False,
      labels=["bajo peso", "normal", "sobrepeso", "obesidad"],
  ).astype(str)


def _generalize_children(children: pd.Series) -> pd.Series:
  return pd.cut(
      children,
      bins=[-1, 0, 2, float("inf")],
      labels=["0", "1-2", "3+"],
  ).astype(str)


def _evaluate_scheme(df: pd.DataFrame, qis: list[str]) -> tuple[dict, pd.Series]:
  grouped = df.groupby(qis, sort=False)
  class_sizes = grouped.size()
  row_class_sizes = grouped["smoker"].transform("size")

  keep_mask = row_class_sizes >= K_THRESHOLD
  published_df = df.loc[keep_mask]

  pub_grouped = published_df.groupby(qis, sort=False)
  smoker_nunique = pub_grouped["smoker"].nunique()
  non_diverse_mask = smoker_nunique <= 1
  non_diverse_classes = int(non_diverse_mask.sum())

  row_smoker_nunique = published_df.groupby(qis, sort=False)["smoker"].transform(
      "nunique"
  )
  non_diverse_records = int((row_smoker_nunique <= 1).sum())

  stats = {
      "quasi_identifiers": list(qis),
      "equivalence_classes": int(len(class_sizes)),
      "k_before_suppression": int(class_sizes.min()),
      "suppressed_records": int((~keep_mask).sum()),
      "published_records": int(keep_mask.sum()),
      "published_classes": int((class_sizes >= K_THRESHOLD).sum()),
      "classes_without_smoker_diversity": non_diverse_classes,
      "records_without_smoker_diversity": non_diverse_records,
  }
  return stats, keep_mask


def pregunta_01():
  """
    Una aseguradora quiere publicar datos de sus afiliados para que un grupo
    de investigación estudie el costo de los seguros, sin que nadie pueda
    reconocer a una persona. El archivo `data/insurance.csv.gz` tiene una fila
    por afiliado con su edad (`age`), sexo (`sex`), índice de masa corporal
    (`bmi`), número de hijos (`children`), si fuma (`smoker`), región
    (`region`) y el costo de su seguro (`charges`).

    El archivo no tiene nombres ni documentos, pero eso no basta: la edad, el
    sexo, el índice de masa corporal, el número de hijos y la región son
    cuasi-identificadores, porque combinados pueden señalar a una persona.
    `smoker` es el atributo sensible que se quiere proteger.

    En este laboratorio usted va a medir el riesgo de reidentificación y a
    decidir qué publicar. Use estas definiciones:

- Una clase de equivalencia es un grupo de registros con los mismos
      valores en todos los cuasi-identificadores. Un conjunto de datos cumple
      k-anonimato si toda clase tiene al menos k registros. Use k = 5.
- `age_group`: `18-29`, `30-39`, `40-49` o `50-64`.
- `bmi_group`: `bajo peso` (menos de 18.5), `normal` (desde 18.5 y menos
      de 25), `sobrepeso` (desde 25 y menos de 30) u `obesidad` (30 o más).
- `children_group`: `0`, `1-2` o `3+`.

    Evalúe dos esquemas de generalización:

- `with_children`: `age_group`, `sex`, `bmi_group`, `children_group` y
      `region`.
- `without_children`: `age_group`, `sex`, `bmi_group` y `region`; el
      número de hijos no se publica.

    En cada esquema, suprima (no publique) los registros de las clases con
    menos de 5 registros. Luego, entre las clases publicadas, identifique las
    que no tienen diversidad en el atributo sensible, es decir, aquellas en
    las que todos los afiliados fuman o ninguno fuma: en esas clases, saber
    que alguien pertenece a ellas revela si fuma.

    Escriba `submission/privacy_report.json` con estas claves:

- `original_k`: el menor tamaño de clase usando los cuasi-identificadores
      originales, sin generalizar.
- `original_unique_records`: cuántos registros son los únicos de su clase
      con los cuasi-identificadores originales.
- `schemes`: un diccionario con una entrada por esquema (`with_children` y
      `without_children`), cada una con las claves `quasi_identifiers` (la
      lista de columnas del esquema), `equivalence_classes` (clases antes de
      suprimir), `k_before_suppression`, `suppressed_records`,
      `published_records`, `published_classes`,
      `classes_without_smoker_diversity` y
      `records_without_smoker_diversity`.
- `selected_scheme`: el esquema que suprime menos registros.
- `mean_charges_original` y `mean_charges_published`: el costo promedio
      de todos los afiliados y el de los registros publicados con el esquema
      seleccionado.
- `smoker_rate_original` y `smoker_rate_published`: la proporción de
      fumadores en ambos casos.

    Escriba también `submission/insurance_published.csv`, sin el índice de
    Pandas, con los registros publicados del esquema seleccionado, en el
    mismo orden del archivo original, y las columnas del esquema seguidas de
    `smoker` y `charges`.

    La función también debe retornar el reporte como un diccionario.

    Ejemplo del formato del reporte:

        {
          "original_k": 1,
          "original_unique_records": 1330,
          "schemes": {
            "with_children": {
              "quasi_identifiers": ["age_group", "sex", ...],
              "equivalence_classes": 278,
              ...
            },
            ...
          },
          ...
        }
    """
  df = pd.read_csv(DATA_PATH, compression="gzip")

  # Riesgo original sin generalizar
  orig_sizes = df.groupby(ORIGINAL_QIS, sort=False).size()
  original_k = int(orig_sizes.min())
  original_unique_records = int((orig_sizes == 1).sum())

  # Generalizaciones
  df["age_group"] = _generalize_age(df["age"])
  df["bmi_group"] = _generalize_bmi(df["bmi"])
  df["children_group"] = _generalize_children(df["children"])

  # Evaluación de esquemas
  schemes_report = {}
  keep_masks = {}
  for name, qis in SCHEMES.items():
    stats, mask = _evaluate_scheme(df, qis)
    schemes_report[name] = stats
    keep_masks[name] = mask

  selected_scheme = min(
      SCHEMES.keys(),
      key=lambda name: schemes_report[name]["suppressed_records"],
  )

  selected_qis = SCHEMES[selected_scheme]
  published_df = df.loc[
      keep_masks[selected_scheme], selected_qis + ["smoker", "charges"]
  ].copy()

  report = {
      "original_k": original_k,
      "original_unique_records": original_unique_records,
      "schemes": schemes_report,
      "selected_scheme": selected_scheme,
      "mean_charges_original": float(df["charges"].mean()),
      "mean_charges_published": float(published_df["charges"].mean()),
      "smoker_rate_original": float((df["smoker"] == "yes").mean()),
      "smoker_rate_published": float((published_df["smoker"] == "yes").mean()),
  }

  REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
  REPORT_PATH.write_text(
      json.dumps(report, indent=2, ensure_ascii=False),
      encoding="utf-8",
  )
  published_df.to_csv(PUBLISHED_PATH, index=False)

  return report