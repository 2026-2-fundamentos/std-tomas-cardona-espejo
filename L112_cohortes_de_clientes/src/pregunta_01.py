from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "sales.csv.gz"
SUBMISSION_DIR = BASE_DIR / "submission"


def build_cohort_analysis() -> pd.DataFrame:
  """
    Una tienda quiere saber si sus clientes vuelven a comprar después de su
    primera compra. Para responder, agrupe a los clientes en cohortes según
    el mes de su primera compra y mida, mes a mes, qué proporción de cada
    cohorte vuelve a comprar. Use `data/sales.csv.gz`, que tiene una fila por
    orden con su cliente (`CustomerID`) y su fecha (`OrderDate`).

    Use estas definiciones:

- `cohort_month`: el mes de la primera compra del cliente, escrito como
      `AAAA-MM`.
- `period_index`: los meses transcurridos desde `cohort_month`; es 0 en el
      mes de la primera compra, 1 en el mes siguiente, y así sucesivamente.
- `active_customers`: la cantidad de clientes distintos de la cohorte que
      compraron en ese período.
- `cohort_size`: la cantidad de clientes de la cohorte, es decir, sus
      clientes activos en el período 0.
- `retention_rate`: `active_customers` sobre `cohort_size`.

    Genere dos archivos en `submission/`:

1. `cohort_retention.csv`, sin el índice de Pandas, con las columnas
       `cohort_month`, `period_index`, `active_customers`, `cohort_size` y
       `retention_rate`, y una fila por cada combinación cohorte–período
       observada, ordenadas por cohorte y período.

2. `cohort_retention_heatmap.png`, un mapa de calor de `retention_rate`
       con una fila por cohorte (eje vertical) y una columna por período
       (eje horizontal). Muestre los valores como porcentajes. Los períodos
       que todavía no se pueden observar para una cohorte no significan
       retención cero: déjelos vacíos en el mapa.

    La función también debe retornar la tabla de retención.
    """
  df = pd.read_csv(DATA_PATH, compression="gzip", sep=None, engine="python")
  df.columns = df.columns.str.strip()

  df["OrderDate"] = pd.to_datetime(df["OrderDate"])
  df = df.dropna(subset=["CustomerID", "OrderDate"]).copy()

  # Período mensual de cada orden y de la primera compra de cada cliente
  df["order_period"] = df["OrderDate"].dt.to_period("M")
  df["cohort_period"] = df.groupby("CustomerID")["order_period"].transform(
      "min"
  )

  # Meses transcurridos desde cohort_month
  df["period_index"] = (
      (df["order_period"].dt.year - df["cohort_period"].dt.year) * 12
      + (df["order_period"].dt.month - df["cohort_period"].dt.month)
  ).astype(int)
  df["cohort_month"] = df["cohort_period"].astype(str)

  # Clientes activos distintos por cohorte y período
  cohort_data = (
      df.groupby(["cohort_month", "period_index"], as_index=False)
      .agg(active_customers=("CustomerID", "nunique"))
      .sort_values(["cohort_month", "period_index"])
      .reset_index(drop=True)
  )

  # Tamaño de cada cohorte (clientes activos en period_index == 0)
  cohort_sizes = (
      cohort_data[cohort_data["period_index"] == 0]
      .set_index("cohort_month")["active_customers"]
      .rename("cohort_size")
  )
  cohort_data = cohort_data.merge(cohort_sizes, on="cohort_month", how="left")
  cohort_data["retention_rate"] = (
      cohort_data["active_customers"] / cohort_data["cohort_size"]
  )

  cohort_retention = cohort_data[[
      "cohort_month",
      "period_index",
      "active_customers",
      "cohort_size",
      "retention_rate",
  ]].copy()

  SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
  cohort_retention.to_csv(
      SUBMISSION_DIR / "cohort_retention.csv", index=False
  )

  # 2. Mapa de calor de retención (%)
  pivot = cohort_retention.pivot(
      index="cohort_month",
      columns="period_index",
      values="retention_rate",
  ).sort_index()
  all_periods = range(
      int(pivot.columns.min()), int(pivot.columns.max()) + 1
  )
  pivot = pivot.reindex(columns=all_periods)

  pct_matrix = pivot.to_numpy(dtype=float) * 100.0
  masked_matrix = np.ma.masked_invalid(pct_matrix)

  n_rows, n_cols = pct_matrix.shape
  fig_w = max(8.0, n_cols * 0.8 + 2.5)
  fig_h = max(5.0, n_rows * 0.5 + 2.0)

  fig, ax = plt.subplots(figsize=(fig_w, fig_h))
  cmap = plt.get_cmap("YlGnBu").copy()
  cmap.set_bad(color="white")

  im = ax.imshow(masked_matrix, aspect="auto", cmap=cmap, vmin=0.0, vmax=100.0)

  ax.set_xticks(np.arange(n_cols))
  ax.set_xticklabels(pivot.columns.tolist())
  ax.set_yticks(np.arange(n_rows))
  ax.set_yticklabels(pivot.index.tolist())

  ax.set_xlabel("Período (meses desde la primera compra)")
  ax.set_ylabel("Cohorte (mes de primera compra)")
  ax.set_title("Retención de clientes por cohorte (%)")

  # Etiquetas en porcentaje solo en celdas observadas
  for i in range(n_rows):
    for j in range(n_cols):
      val = pct_matrix[i, j]
      if not np.isnan(val):
        text_color = "white" if val >= 55.0 else "black"
        ax.text(
            j,
            i,
            f"{val:.1f}%",
            ha="center",
            va="center",
            color=text_color,
            fontsize=8,
        )

  cbar = fig.colorbar(im, ax=ax)
  cbar.set_label("Tasa de retención (%)")

  fig.tight_layout()
  fig.savefig(SUBMISSION_DIR / "cohort_retention_heatmap.png", dpi=150)
  plt.close(fig)

  return cohort_retention