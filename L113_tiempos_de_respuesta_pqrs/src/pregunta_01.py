from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SUBMISSION_DIR = BASE_DIR / "submission"

DAY_ORDER_EN = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]
DAY_ORDER_ES = [
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
    "Sábado",
    "Domingo",
]


def _load_channel(path: Path, channel: str) -> pd.DataFrame:
    df = pd.read_csv(path, compression="gzip", sep=None, engine="python")
    df.columns = df.columns.str.strip()
    df = df.drop_duplicates().copy()
    df["channel"] = channel
    return df


def _order_days(df: pd.DataFrame) -> pd.DataFrame:
    present = set(df["day_name"].dropna().unique())
    if present.issubset(set(DAY_ORDER_EN)):
        order = DAY_ORDER_EN
    elif present.issubset(set(DAY_ORDER_ES)):
        order = DAY_ORDER_ES
    else:
        norm_map = {
            "monday": 0,
            "lunes": 0,
            "tuesday": 1,
            "martes": 1,
            "wednesday": 2,
            "miércoles": 2,
            "miercoles": 2,
            "thursday": 3,
            "jueves": 3,
            "friday": 4,
            "viernes": 4,
            "saturday": 5,
            "sábado": 5,
            "sabado": 5,
            "sunday": 6,
            "domingo": 6,
        }
        df = df.copy()
        df["_day_idx"] = (
            df["day_name"].str.strip().str.lower().map(norm_map).fillna(99)
        )
        return (
            df.sort_values("_day_idx")
            .drop(columns=["_day_idx"])
            .reset_index(drop=True)
        )

    df = df.copy()
    df["day_name"] = pd.Categorical(df["day_name"], categories=order, ordered=True)
    df = df.sort_values("day_name").reset_index(drop=True)
    df["day_name"] = df["day_name"].astype(str)
    return df


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df_letter = _load_channel(
        DATA_DIR / "historical_requests_letter.csv.gz", "letter"
    )
    df_web = _load_channel(
        DATA_DIR / "historical_requests_web.csv.gz", "web"
    )

    df = pd.concat([df_letter, df_web], ignore_index=True)

    df["day_name"] = df["day_name"].astype(str).str.strip()
    df["in_dt"] = pd.to_datetime(df["in_date"])
    df["out_dt"] = pd.to_datetime(df["out_date"], errors="coerce")

    df["is_answered"] = df["out_dt"].notna()
    df["is_pending"] = ~df["is_answered"]
    df["year"] = df["in_dt"].dt.year.astype(int)

    # Días calendario y días hábiles posteriores a in_date hasta out_date incluida
    df["calendar_days"] = np.nan
    df["business_days"] = np.nan

    answered_mask = df["is_answered"]
    in_dates = df.loc[answered_mask, "in_dt"].values.astype("datetime64[D]")
    out_dates = df.loc[answered_mask, "out_dt"].values.astype("datetime64[D]")

    df.loc[answered_mask, "calendar_days"] = (
        df.loc[answered_mask, "out_dt"] - df.loc[answered_mask, "in_dt"]
    ).dt.days
    df.loc[answered_mask, "business_days"] = np.maximum(
        0,
        np.busday_count(
            in_dates + np.timedelta64(1, "D"),
            out_dates + np.timedelta64(1, "D"),
        ),
    )

    # Cumplimiento del plazo: respondida en <= 15 días hábiles (pendientes = False)
    df["on_time"] = df["is_answered"] & (df["business_days"] <= 15)

    # 1. channel_summary.csv
    channel_summary = (
        df.groupby("channel", as_index=False)
        .agg(
            requests=("channel", "size"),
            answered=("is_answered", "sum"),
            pending=("is_pending", "sum"),
            median_business_days=("business_days", "median"),
            on_time_rate=("on_time", "mean"),
        )
        .sort_values("channel", ascending=True)
        .reset_index(drop=True)
    )
    channel_summary["requests"] = channel_summary["requests"].astype(int)
    channel_summary["answered"] = channel_summary["answered"].astype(int)
    channel_summary["pending"] = channel_summary["pending"].astype(int)

    # 2. yearly_summary.csv
    yearly_summary = (
        df.groupby(["year", "channel"], as_index=False)
        .agg(
            requests=("channel", "size"),
            pending=("is_pending", "sum"),
            on_time_rate=("on_time", "mean"),
        )
        .sort_values(["year", "channel"], ascending=[True, True])
        .reset_index(drop=True)
    )
    yearly_summary["requests"] = yearly_summary["requests"].astype(int)
    yearly_summary["pending"] = yearly_summary["pending"].astype(int)

    # 3. entry_day_summary.csv
    entry_day_summary = df.groupby("day_name", as_index=False).agg(
        requests=("channel", "size"),
        median_calendar_days=("calendar_days", "median"),
        median_business_days=("business_days", "median"),
    )
    entry_day_summary["requests"] = entry_day_summary["requests"].astype(int)
    entry_day_summary = _order_days(entry_day_summary)[
        ["day_name", "requests", "median_calendar_days", "median_business_days"]
    ]

    # Exportar resultados
    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    channel_summary.to_csv(SUBMISSION_DIR / "channel_summary.csv", index=False)
    yearly_summary.to_csv(SUBMISSION_DIR / "yearly_summary.csv", index=False)
    entry_day_summary.to_csv(
        SUBMISSION_DIR / "entry_day_summary.csv", index=False
    )

    return channel_summary, yearly_summary, entry_day_summary