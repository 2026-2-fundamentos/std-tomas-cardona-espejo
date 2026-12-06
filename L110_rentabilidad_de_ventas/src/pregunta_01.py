from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "superstore_orders.csv.gz"
SUBMISSION_DIR = BASE_DIR / "submission"

DISCOUNT_ORDER = ["0%", "1%-5%", "6%-10%", "más de 10%"]


def _to_numeric(series: pd.Series) -> pd.Series:
  if pd.api.types.is_numeric_dtype(series):
    return series
  cleaned = (
      series.astype(str)
      .str.strip()
      .str.replace("$", "", regex=False)
      .str.replace("%", "", regex=False)
      .str.replace(",", ".", regex=False)
  )
  return pd.to_numeric(cleaned, errors="coerce")


def _classify_discount(discount: pd.Series) -> pd.Series:
  return pd.cut(
      discount,
      bins=[float("-inf"), 0.0, 0.05, 0.10, float("inf")],
      right=True,
      labels=DISCOUNT_ORDER,
  )


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
  df = pd.read_csv(DATA_PATH, compression="gzip", sep=None, engine="python")

  # Limpieza de espacios en nombres de columnas y valores de texto
  df.columns = df.columns.str.strip()
  for col in ["Order ID", "Customer Segment", "Product Category"]:
    if col in df.columns:
      df[col] = df[col].astype(str).str.strip()

  # Conversión numérica robusta
  for col in ["Sales", "Profit", "Discount"]:
    df[col] = _to_numeric(df[col])

  df = df.dropna(subset=["Sales", "Profit", "Discount"]).copy()

  df["is_loss"] = df["Profit"] < 0
  df["loss_amount"] = (-df["Profit"]).where(df["is_loss"], 0.0)
  df["discount_band"] = _classify_discount(df["Discount"])

  # 1. profitability_summary.csv
  lines = int(len(df))
  orders = int(df["Order ID"].nunique())
  sales = float(df["Sales"].sum())
  profit = float(df["Profit"].sum())
  loss_lines = int(df["is_loss"].sum())
  lost_profit = float(df["loss_amount"].sum())

  profitability_summary = pd.DataFrame([{
      "lines": lines,
      "orders": orders,
      "sales": sales,
      "profit": profit,
      "profit_margin": profit / sales if sales != 0 else 0.0,
      "loss_lines": loss_lines,
      "loss_line_rate": loss_lines / lines if lines != 0 else 0.0,
      "lost_profit": lost_profit,
  }])

  # 2. discount_summary.csv
  discount_summary = (
      df.groupby("discount_band", observed=False)
      .agg(
          lines=("Order ID", "size"),
          sales=("Sales", "sum"),
          profit=("Profit", "sum"),
          loss_lines=("is_loss", "sum"),
          lost_profit=("loss_amount", "sum"),
      )
      .reindex(DISCOUNT_ORDER)
      .reset_index()
  )
  discount_summary["profit_margin"] = (
      discount_summary["profit"] / discount_summary["sales"]
  )
  discount_summary["loss_line_rate"] = (
      discount_summary["loss_lines"] / discount_summary["lines"]
  )
  discount_summary = discount_summary[[
      "discount_band",
      "lines",
      "sales",
      "profit",
      "profit_margin",
      "loss_line_rate",
      "lost_profit",
  ]]

  # 3. priority_segments.csv
  segments = (
      df.groupby(["Customer Segment", "Product Category"], as_index=False)
      .agg(
          lines=("Order ID", "size"),
          sales=("Sales", "sum"),
          profit=("Profit", "sum"),
          lost_profit=("loss_amount", "sum"),
      )
  )
  segments = segments[segments["lines"] >= 100].copy()
  segments["profit_margin"] = segments["profit"] / segments["sales"]
  priority_segments = (
      segments.sort_values("lost_profit", ascending=False)
      .head(5)[
          [
              "Customer Segment",
              "Product Category",
              "lines",
              "sales",
              "profit",
              "profit_margin",
              "lost_profit",
          ]
      ]
      .reset_index(drop=True)
  )

  # Guardar archivos
  SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
  profitability_summary.to_csv(
      SUBMISSION_DIR / "profitability_summary.csv", index=False
  )
  discount_summary.to_csv(
      SUBMISSION_DIR / "discount_summary.csv", index=False
  )
  priority_segments.to_csv(
      SUBMISSION_DIR / "priority_segments.csv", index=False
  )

  return profitability_summary, discount_summary, priority_segments