"""Calculations shared by all ELSA dashboard views."""
import numpy as np
import pandas as pd

CHANNEL = "Marketing Channels"
TIER = "Subscription_Tier"
SCORE = "Customer Satisfaction Post Refund"
REVENUE = "Revenue Generated"
UNITS = "Units Sold"
MONTHS = "Subscription Length"
DISCOUNT = "Discount Level"
PRICE = "Bundle Price"
TOTALS = [REVENUE, "Budget", "Clicks", "Conversions", UNITS]
RATIOS = {
    "ROAS": (REVENUE, "Budget"),
    "Conversion rate": ("Conversions", "Clicks"),
    "Revenue per unit": (REVENUE, UNITS),
    "Revenue per click": (REVENUE, "Clicks"),
    "Cost per click": ("Budget", "Clicks"),
    "Cost per conversion": ("Budget", "Conversions"),
}


def validate(df):
    numeric = TOTALS + [MONTHS, DISCOUNT, PRICE, SCORE, "ROI"]
    required = numeric + [CHANNEL, TIER, "Customer_ID", "Campaign_ID"]
    missing = set(required) - set(df)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    if df.empty or df[required].isna().any().any():
        raise ValueError("Check for an empty sheet or missing required values.")
    if not all(pd.api.types.is_numeric_dtype(df[k]) for k in numeric):
        raise ValueError("Expected numeric measures. Check the workbook column types.")
    if not np.isfinite(df[numeric]).all().all():
        raise ValueError("Measures must be finite.")
    if (df[TOTALS + [MONTHS, PRICE]] < 0).any().any() or not df[DISCOUNT].between(0, 1).all():
        raise ValueError("Check negative amounts, counts or duration and discounts outside 0–1.")


def performance(df, group=None):
    source = df.groupby(group) if group else df
    totals = source[TOTALS].sum()
    if not group:
        totals = totals.to_frame().T
    for name, (numerator, denominator) in RATIOS.items():
        totals[name] = totals[numerator] / totals[denominator].replace(0, np.nan)
    totals["Revenue less budget"] = totals[REVENUE] - totals["Budget"]
    totals["Customers"] = source["Customer_ID"].nunique()
    totals["Mean satisfaction"] = source[SCORE].mean()
    totals["Mean supplied ROI"] = source["ROI"].mean()
    return totals


def tier_sales(df):
    return df.pivot_table(index=TIER, columns=CHANNEL, values=UNITS, aggfunc="sum")


def quality_flags(df):
    estimate = df[REVENUE] / df["Budget"].replace(0, np.nan) - 1
    return pd.DataFrame({
        "Conversions exceed clicks": df.Conversions > df.Clicks,
        "ROI differs from revenue less budget divided by budget":
            ~np.isclose(df.ROI, estimate, atol=0.005, rtol=0),
        "Repeated campaign ID": df.Campaign_ID.duplicated(keep=False),
        "Zero denominator": df[["Clicks", "Conversions", "Budget", UNITS]].eq(0).any(axis=1),
    })
