"""DelayLens dashboard: seller level late delivery risk."""
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent

st.set_page_config(page_title="DelayLens", layout="wide")
st.title("DelayLens: late delivery risk")
st.caption("Validation period (March to May 2018). Historical Olist data, "
           "CC BY-NC-SA 4.0. Model estimates, not proof of seller fault.")

sellers = pd.read_csv(HERE / "seller_risk.csv")
orders = pd.read_csv(HERE / "order_risk.csv")

minimum = st.slider("Minimum orders per seller", 1, 100, 20)
view = sellers[sellers["orders"] >= minimum]
if view.empty:
    st.warning("No seller has that many orders. Lower the minimum.")
    st.stop()

total = view["orders"].sum()
a, b, c = st.columns(3)
a.metric("Sellers", f"{len(view):,}")
b.metric("Orders", f"{total:,}")
c.metric("Actual late rate",
         f"{(view['actual_late_rate'] * view['orders']).sum() / total:.1%}")

st.subheader("Sellers with the highest average risk")
st.bar_chart(view.head(15).set_index("main_seller_id")["average_risk"])
st.dataframe(view, hide_index=True)

st.subheader("Why is an order risky?")
choice = st.selectbox("Seller", ["All sellers"] + view["main_seller_id"].tolist())
shown = orders
if choice != "All sellers":
    shown = orders[orders["main_seller_id"] == choice]
if shown.empty:
    st.info("This seller has no order among the 200 riskiest orders.")
else:
    st.dataframe(shown, hide_index=True)
st.caption("Reasons show how the model behaves when one value is replaced by "
           "a typical value. They are not proven causes.")