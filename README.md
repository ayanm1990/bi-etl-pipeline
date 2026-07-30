# BI ETL Pipeline

A Python ETL pipeline that pulls two messy raw sources (CRM export +
support ticket export), cleans and standardizes them, joins them into a
single account-level model, and produces a region-level KPI summary
ready to plug into Power BI, Tableau, or Looker.

This mirrors pipelines I build in BI roles: multiple source systems in,
one clean analysis-ready layer out, with dashboards sitting on top.

## Pipeline steps

1. **Extract** — read raw CRM and support-ticket CSVs (synthetic data,
   deliberately messy: inconsistent region labels, mixed date formats,
   missing values — the kind of thing every real export looks like).
2. **Transform** — standardize region names, parse dates, fill/flag
   missing values, aggregate ticket-level data to account level, and
   join into one account model.
3. **Load** — write `output/account_model.csv` (row-per-account, ready
   for a BI tool) and `output/kpi_summary_by_region.csv` (pre-aggregated
   KPIs: accounts, MRR, avg CSAT, avg resolution time by region).

## Run it

```bash
pip install -r requirements.txt
python etl_pipeline.py
```

Sample output:

```
       region  accounts  total_mrr_usd  avg_csat  avg_resolution_hours
        LATAM       143      356615.20      4.08                   6.7
         EMEA       140      330908.50      4.21                   6.5
         APAC        80      215900.79      4.13                   6.4
North America        69      178278.68      3.95                   6.3
```

## Files

```
raw_data/
  crm_export.csv          # messy synthetic CRM data
  support_tickets.csv     # messy synthetic support ticket data
output/
  account_model.csv       # cleaned, joined, analysis-ready
  kpi_summary_by_region.csv
etl_pipeline.py
```

## Next step (BI layer)

`output/account_model.csv` is designed to be dropped straight into
Power BI / Tableau to build:
- MRR and account count by region and plan
- CSAT vs. resolution-time correlation
- Cohort view by signup month

## Possible extensions

- Swap the CSVs for a real API/database source (e.g. BigQuery,
  Postgres) using the same transform logic
- Schedule with a lightweight orchestrator (cron, Airflow, or a GitHub
  Action) for recurring refreshes
- Add data-quality checks (e.g. `pandera` or `great_expectations`) as a
  validation step before load
