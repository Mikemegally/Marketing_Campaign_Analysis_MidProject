from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd
import plotly.express as px
import streamlit as st

from analytics_metrics import (
    CHANNEL, DISCOUNT, MONTHS, PRICE, REVENUE, SCORE, TIER, UNITS,
    performance, quality_flags, tier_sales, validate,
)

st.set_page_config(page_title="ELSA | Campaign performance", layout="wide")
BOOK = Path(__file__).with_name("Cleaned Product Performance.xlsx")
PAGES = ["Executive Overview", "Marketing Performance", "Product & Sales Performance",
         "Customer Analysis", "Exploratory Data Analysis"]
COLORS = {"Affiliate": "#088579", "Facebook": "#4266cf",
          "Google": "#c76a19", "TikTok": "#9255bf"}
LABELS = {CHANNEL: "Channel", TIER: "Subscription tier", MONTHS: "Duration (months)",
          SCORE: "Post-refund satisfaction", REVENUE: "Revenue", "ROI": "Supplied ROI"}


@st.cache_data
def load_data(modified_ns):
    data = pd.read_excel(BOOK)
    data = data.loc[:, ~data.columns.str.startswith("Unnamed:")]
    validate(data)
    return data


def reset():
    for key in list(st.session_state):
        if key.startswith("filter_"):
            del st.session_state[key]


def filters(data):
    st.subheader("Filters")
    mask = pd.Series(True, index=data.index)
    for key in [CHANNEL, TIER, SCORE]:
        options = sorted(data[key].unique().tolist())
        chosen = st.multiselect(LABELS[key], options, placeholder="All",
                                key="filter_" + key)
        if chosen:
            mask &= data[key].isin(chosen)
    for key in [MONTHS, DISCOUNT, "Budget", PRICE]:
        values = data[key]
        if key == DISCOUNT:
            values = (values * 100).round(6)
        low, high = float(values.min()), float(values.max())
        if high > low:
            fmt = "%.0f%%" if key == DISCOUNT else "%.0f" if key == MONTHS else "%.2f"
            bounds = st.slider(LABELS.get(key, key), low, high, (low, high),
                               step=1.0 if key in [MONTHS, DISCOUNT] else 0.01,
                               format=fmt, key="filter_" + key)
            mask &= values.between(*bounds)
    st.button("Reset filters", on_click=reset, width="stretch")
    st.caption(f"{mask.sum():,} of {len(data):,} campaigns")
    return data.loc[mask]


def display(key, value):
    if pd.isna(value):
        return "—"
    if key == "Conversion rate":
        return f"{value:.2%}"
    if key == "ROAS":
        return f"{value:.2f}×"
    for scale, suffix in [(1e9, "B"), (1e6, "M"), (1e3, "K")]:
        if abs(value) >= scale:
            return f"{value / scale:,.2f}{suffix}"
    return f"{value:,.2f}"


def cards(*keys):
    for col, key in zip(st.columns(len(keys)), keys):
        col.metric(LABELS.get(key, key), display(key, total[key]), border=True,
                   help=f"{total[key]:,.4f}" if pd.notna(total[key]) else "Undefined denominator")


def chart(fig, title):
    fig.update_layout(title=title, height=345, margin=dict(l=12, r=12, t=55, b=15),
                      legend_title_text="", legend=dict(orientation="h", y=-0.32, yanchor="top"))
    st.plotly_chart(fig, width="stretch")


def channel_chart(key, title):
    ordered = channels.sort_values(key, ascending=False).reset_index()
    fig = px.bar(ordered, x=CHANNEL, y=key, color=CHANNEL, color_discrete_map=COLORS,
                 text=[display(key, v) for v in ordered[key]], labels=LABELS)
    fig.update_layout(showlegend=False, xaxis_title=None)
    if key == "Conversion rate":
        fig.update_yaxes(tickformat=".0%")
    if key == "ROAS" and pd.notna(total[key]):
        fig.add_hline(y=total[key], line_dash="dot", line_color="#8995a5")
        title += " · dotted line = selection"
    chart(fig, title)


def leader(key, lowest=False):
    values = channels[key].dropna()
    if values.empty:
        return "Unavailable"
    best = values.min() if lowest else values.max()
    return ", ".join(values[values == best].index) + " · " + display(key, best)


def overview():
    cards(REVENUE, "Budget", "ROAS", "Conversion rate")
    left, right = st.columns(2)
    with left:
        channel_chart("ROAS", "Return on ad spend by channel")
    with right:
        share = channels[[REVENUE, "Budget"]].copy()
        share = share.div(share.sum().replace(0, float("nan"))).reset_index()
        fig = px.bar(share.melt(id_vars=CHANNEL), x="value", y="variable", color=CHANNEL,
                     color_discrete_map=COLORS, orientation="h", text_auto=".1%",
                     labels={"variable": "", "value": "", **LABELS})
        chart(fig.update_xaxes(tickformat=".0%"), "Revenue and budget shares")
    st.info(f"Highest ROAS — **{leader('ROAS')}**  \n"
            f"Most revenue — **{leader(REVENUE)}**  \n"
            "Compare revenue share with budget share before testing a change in allocation.")
    cards("Revenue less budget", UNITS, "Customers", "Conversions")
    st.caption("Revenue less budget excludes other costs. ROAS uses budget as a proxy for ad spend.")


def marketing():
    cards("Clicks", "Conversions", "Cost per click", "Cost per conversion")
    left, right = st.columns(2)
    with left:
        channel_chart("Conversion rate", "Conversions per click")
        channel_chart("Cost per conversion", "Budget per conversion")
        channel_chart("Mean supplied ROI", "Mean ROI · workbook units")
    with right:
        chart(px.funnel(x=[total.Clicks, total.Conversions], y=["Clicks", "Conversions"]),
              "Click and conversion totals")
        chart(px.scatter(df, x="Budget", y=REVENUE, color=CHANNEL, opacity=.4,
                         color_discrete_map=COLORS, labels=LABELS), "Campaign budget vs revenue")
        if df.Budget.nunique() > 1 and df[REVENUE].nunique() > 1:
            st.write(f"Budget–revenue correlation **{df.Budget.corr(df[REVENUE]):.3f}**. "
                     "This association alone cannot predict the effect of additional spend.")
        st.info(f"Lowest cost per conversion — **{leader('Cost per conversion', True)}**  \n"
                f"Highest conversion rate — **{leader('Conversion rate')}**")
    st.caption("ROI comes from the workbook. Its formula and units are unconfirmed. "
               "Conversion rate is conversions divided by clicks. Multiple conversions may occur per click.")
    st.dataframe(channels.rename(columns=LABELS).rename_axis("Channel"),
                 column_config={"Conversion rate": st.column_config.NumberColumn(format="percent")})


def products():
    cards(UNITS, "Revenue per unit", "Revenue per click", REVENUE)
    sales = tier_sales(df)
    st.subheader("Leading channels by units sold")
    for col, (tier, row) in zip(st.columns(len(sales)), sales.iterrows()):
        col.metric(tier, ", ".join(row[row == row.max()].index), help=f"{row.max():,.0f} units")
        col.caption(f"{row.max():,.0f} units")
    left, right = st.columns(2)
    with left:
        chart(px.imshow(sales, text_auto=",.0f", aspect="auto", color_continuous_scale="Teal",
                        labels={"x": "Channel", "y": "Tier", "color": "Units"}),
              "Units sold by tier and channel")
        chart(px.scatter(df, x=PRICE, y=REVENUE, color=CHANNEL, opacity=.4,
                         color_discrete_map=COLORS, labels=LABELS), "Bundle price vs campaign revenue")
    with right:
        measure = st.selectbox("Tier comparison", [UNITS, REVENUE])
        chart(px.bar(performance(df, TIER).reset_index(), x=TIER, y=measure,
                     text_auto=".3s", labels=LABELS), f"{measure} by tier")
        discount = df.groupby(DISCOUNT)[UNITS].mean().reset_index()
        chart(px.bar(discount, x=DISCOUNT, y=UNITS).update_xaxes(tickformat=".0%"),
              "Mean units per campaign by discount")


def customers():
    cards("Customers", "Mean satisfaction", UNITS)
    left, right = st.columns(2)
    with left:
        counts = df.groupby(MONTHS).Customer_ID.nunique().reset_index(name="Customers")
        chart(px.bar(counts, x=MONTHS, y="Customers", labels=LABELS), "Customers by subscription duration")
    with right:
        chart(px.box(df, x=TIER, y=SCORE, labels=LABELS), "Post-refund satisfaction by tier")
    st.dataframe(performance(df, TIER)[["Customers", "Mean satisfaction", REVENUE, UNITS]]
                 .rename_axis("Subscription tier"))
    st.caption("Duration measures subscription length. The workbook lacks calendar dates and "
               "repeat purchase histories for trend, retention and lifetime value analysis.")


@st.cache_data(max_entries=3)
def excel(records):
    buffer = BytesIO()
    records.to_excel(buffer, index=False, engine="openpyxl")
    return buffer.getvalue()


def explore():
    label = st.selectbox("Distribution", [CHANNEL, TIER, *df.select_dtypes("number").columns],
                         format_func=lambda k: LABELS.get(k, k))
    chart(px.histogram(df, x=label, nbins=40, labels=LABELS), "Campaign distribution")
    st.subheader("Data quality")
    st.caption("Checks are diagnostic. ROI is compared to (revenue − budget) / budget "
               "with a tolerance of 0.005. Confirm attribution and cost definitions before excluding rows.")
    st.dataframe(flags.sum().rename("Flagged rows"))
    issue = st.selectbox("Inspect records", ["All records", *flags.columns])
    records = df if issue == "All records" else df[flags[issue]]
    st.dataframe(records.rename(columns=LABELS))
    st.caption("Downloads include all sidebar-filtered records with the original column names.")
    st.download_button("Download CSV", df.to_csv(index=False), "campaigns.csv", "text/csv", on_click="ignore")
    st.download_button("Download Excel", excel(df), "campaigns.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", on_click="ignore")


try:
    data = load_data(BOOK.stat().st_mtime_ns)
except (OSError, ValueError, BadZipFile) as error:
    st.error(f"Could not load {BOOK.name}. {error}")
    st.stop()

with st.sidebar:
    st.header("ELSA · Marketing")
    page = st.radio("Workspace", PAGES, label_visibility="collapsed")
    st.divider()
    df = filters(data)

st.title(page)
if df.empty:
    st.warning("No matching campaigns. Widen the ranges or reset filters.")
    st.stop()

total = performance(df).iloc[0]
channels = performance(df, CHANNEL)
flags = quality_flags(df)
st.caption(f"{len(df):,} campaigns · Amounts in source currency units · "
           f"{(df.Conversions > df.Clicks).sum():,} campaigns with more conversions than clicks. "
           "See Exploratory Data Analysis for checks.")
views = [overview, marketing, products, customers, explore]
views[PAGES.index(page)]()
