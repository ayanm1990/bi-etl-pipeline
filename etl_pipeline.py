"""
BI ETL Pipeline
---------------
Extracts two messy raw sources (CRM export + support ticket export),
cleans and standardizes them, joins them into a single account-level
model, and writes out an analysis-ready table plus a small KPI summary.

This mirrors the kind of pipeline I build in BI roles: pulling from
multiple systems (CRM, support/ticketing, billing) into one clean layer
that dashboards (Power BI / Tableau / Looker) sit on top of.

Run:
    python etl_pipeline.py
"""

import pandas as pd
import numpy as np
from pathlib import Path

RAW_DIR = Path(__file__).parent / "raw_data"
OUT_DIR = Path(__file__).parent / "output"
OUT_DIR.mkdir(exist_ok=True)

REGION_MAP = {
    "north-america": "North America", "na": "North America",
    "north america": "North America",
    "emea": "EMEA", "apac": "APAC", "latam": "LATAM",
}


def extract():
    crm = pd.read_csv(RAW_DIR / "crm_export.csv")
    tickets = pd.read_csv(RAW_DIR / "support_tickets.csv")
    return crm, tickets


def clean_crm(crm: pd.DataFrame) -> pd.DataFrame:
    df = crm.copy()
    df["region_clean"] = df["Region"].str.strip().str.lower().map(REGION_MAP)
    df["signup_date"] = pd.to_datetime(df["signup_date"], format="%m/%d/%Y", errors="coerce")
    df["plan"] = df["plan"].fillna("Unknown")
    df["mrr_usd"] = df["mrr_usd"].round(2)
    df = df.rename(columns={"acct_id": "account_id"})
    return df[["account_id", "region_clean", "signup_date", "plan", "mrr_usd"]]


def clean_tickets(tickets: pd.DataFrame) -> pd.DataFrame:
    df = tickets.copy()
    df["ticket_date"] = pd.to_datetime(df["ticket_date"], errors="coerce")
    df["csat_score"] = df["csat_score"].astype(float)
    return df


def transform(crm_clean: pd.DataFrame, tickets_clean: pd.DataFrame) -> pd.DataFrame:
    ticket_agg = (
        tickets_clean.groupby("account_id")
        .agg(
            ticket_count=("ticket_date", "count"),
            avg_csat=("csat_score", "mean"),
            avg_resolution_hours=("resolution_hours", "mean"),
        )
        .reset_index()
    )

    account_model = crm_clean.merge(ticket_agg, on="account_id", how="left")
    account_model["ticket_count"] = account_model["ticket_count"].fillna(0).astype(int)
    account_model["avg_csat"] = account_model["avg_csat"].round(2)
    account_model["avg_resolution_hours"] = account_model["avg_resolution_hours"].round(1)
    account_model["annual_value_usd"] = (account_model["mrr_usd"] * 12).round(2)

    return account_model


def build_kpi_summary(account_model: pd.DataFrame) -> pd.DataFrame:
    summary = (
        account_model.groupby("region_clean")
        .agg(
            accounts=("account_id", "count"),
            total_mrr_usd=("mrr_usd", "sum"),
            avg_csat=("avg_csat", "mean"),
            avg_resolution_hours=("avg_resolution_hours", "mean"),
        )
        .reset_index()
        .rename(columns={"region_clean": "region"})
    )
    summary["total_mrr_usd"] = summary["total_mrr_usd"].round(2)
    summary["avg_csat"] = summary["avg_csat"].round(2)
    summary["avg_resolution_hours"] = summary["avg_resolution_hours"].round(1)
    return summary.sort_values("total_mrr_usd", ascending=False)


def load(account_model: pd.DataFrame, kpi_summary: pd.DataFrame):
    account_model.to_csv(OUT_DIR / "account_model.csv", index=False)
    kpi_summary.to_csv(OUT_DIR / "kpi_summary_by_region.csv", index=False)


def main():
    crm, tickets = extract()
    crm_clean = clean_crm(crm)
    tickets_clean = clean_tickets(tickets)
    account_model = transform(crm_clean, tickets_clean)
    kpi_summary = build_kpi_summary(account_model)
    load(account_model, kpi_summary)

    print("Pipeline complete.")
    print(f"  Accounts processed: {len(account_model)}")
    print(f"  Output: {OUT_DIR / 'account_model.csv'}")
    print(f"  Output: {OUT_DIR / 'kpi_summary_by_region.csv'}\n")
    print(kpi_summary.to_string(index=False))


if __name__ == "__main__":
    main()
