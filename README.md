# ELSA marketing and product performance

A Streamlit dashboard for exploring the included cleaned campaign workbook. Run from the repository root with Python 3.12.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run Product_Performance_MidProject.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. The original analysis notebook references a separate raw file and is optional.

## Using the dashboard

1. **Executive Overview** compares return on ad spend (ROAS), budget and revenue shares.
2. **Marketing Performance** compares channels, costs and the relationship between budget and revenue.
3. **Product & Sales Performance** ranks channels by total units sold within each tier and explores discounts and bundle prices.
4. **Customer Analysis** compares distinct customer counts, subscription duration and post-refund satisfaction.
5. **Exploratory Data Analysis** displays distributions, diagnostic flags and campaign records. CSV and Excel downloads include all sidebar-filtered rows. The issue selector only narrows the on-screen table.

All views share seven filters. Empty multiselects include all values. Reset filters restores the full workbook. Replacing the workbook with an updated copy invalidates the cached data on rerun.

## Calculation notes

- Overall and channel ratios divide totals. ROAS uses revenue / budget, conversion rate uses conversions / clicks, and unit costs use budget / clicks or conversions. Undefined ratios display as a dash or blank.
- Budget approximates spend. Revenue less budget excludes other costs. The workbook does not specify currency or the definition of ROI. The channel table shows the arithmetic mean of the supplied ROI. The diagnostic compares each ROI with (revenue − budget) / budget, allowing 0.005 rounding error.
- Review campaigns with conversions above clicks before interpreting conversion rates. Flags do not remove records. Confirm attribution rules and the unit of each record before making budget decisions.
- Subscription duration is not a calendar date. Historical trends, acquisition costs per new customer, retention, churn and lifetime value need additional data. Correlation does not establish incremental sales.
- The integration test checks the included 10,000-row workbook. Update its reference values if the source changes.
