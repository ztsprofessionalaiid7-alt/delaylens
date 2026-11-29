"""DelayLens - Step 1: load, profile, label, join, clean, distance, report."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

FILES = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "geo": "olist_geolocation_dataset.csv",
    "translation": "product_category_name_translation.csv",
}
DATE_COLS = [
    "order_purchase_timestamp",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]
quality_log = []


def log(step, count, reason):
    quality_log.append((step, int(count), reason))
    print(f"[{step}] {int(count)} - {reason}")


def load_tables():
    missing = [f for f in FILES.values() if not (RAW / f).exists()]
    if missing:
        raise SystemExit(f"Missing files in {RAW}:\n" + "\n".join(missing))
    zip_cols = [
        "customer_zip_code_prefix",
        "seller_zip_code_prefix",
        "geolocation_zip_code_prefix",
    ]
    return {
        name: pd.read_csv(
            RAW / file, encoding="utf-8-sig", dtype={c: str for c in zip_cols}
        )
        for name, file in FILES.items()
    }


def write_overview(tables):
    lines = ["# Data overview", ""]
    for name, df in tables.items():
        lines += [
            f"## {name} ({FILES[name]})",
            f"- rows: {len(df)}",
            f"- columns: {df.shape[1]}",
            f"- fully duplicated rows: {df.duplicated().sum()}",
            "",
            "| column | type | missing | unique |",
            "|---|---|---|---|",
        ]
        for col in df.columns:
            lines.append(
                f"| {col} | {df[col].dtype} | {df[col].isna().sum()} | {df[col].nunique()} |"
            )
        lines.append("")
    lines += [
        "## Table relationships",
        "- orders.customer_id -> customers.customer_id",
        "- items.order_id -> orders.order_id (many items per order)",
        "- payments.order_id -> orders.order_id (many payments per order)",
        "- items.product_id -> products.product_id",
        "- items.seller_id -> sellers.seller_id",
        "- zip code prefix -> geo (many rows per zip)",
        "- products.product_category_name -> translation",
    ]
    (REPORTS / "data_overview.md").write_text("\n".join(lines), encoding="utf-8")


def drop_duplicates(tables):
    for name, df in tables.items():
        n = df.duplicated().sum()
        if n:
            tables[name] = df.drop_duplicates()
            log(f"duplicates:{name}", n, "fully duplicated rows removed")
    return tables


def keep(df, mask, step, reason):
    log(step, (~mask).sum(), reason)
    return df[mask].copy()


def build_orders(orders):
    df = orders.copy()
    for col in DATE_COLS:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    n = df.duplicated("order_id").sum()
    df = df.drop_duplicates("order_id")
    log("orders:duplicate_id", n, "repeated order_id removed")

    df = keep(df, df["order_status"] == "delivered",
              "orders:status", "not delivered (canceled etc.) removed")
    df = keep(df, df[DATE_COLS].notna().all(axis=1),
              "orders:missing_date", "missing purchase/delivery/estimate date removed")
    valid = (
        (df["order_delivered_customer_date"] >= df["order_purchase_timestamp"])
        & (df["order_estimated_delivery_date"].dt.normalize()
           >= df["order_purchase_timestamp"].dt.normalize())
    )
    df = keep(df, valid, "orders:impossible_date",
              "delivery or estimate earlier than purchase removed")

    # Label: compare calendar dates only
    df["late"] = (
        df["order_delivered_customer_date"].dt.normalize()
        > df["order_estimated_delivery_date"].dt.normalize()
    ).astype(int)
    return df


def zip_locations(geo):
    g = geo.copy()
    g["zip"] = g["geolocation_zip_code_prefix"].str.zfill(5)
    inside = g["geolocation_lat"].between(-34, 6) & g["geolocation_lng"].between(-74, -34)
    g = keep(g, inside, "geo:outside_brazil", "coordinates outside Brazil removed")
    out = g.groupby("zip", as_index=False)[["geolocation_lat", "geolocation_lng"]].median()
    out.columns = ["zip", "lat", "lng"]
    log("geo:zip_rows", len(g) - len(out), "extra rows merged (median per zip)")
    return out


def haversine_km(lat1, lng1, lat2, lng2):
    lat1, lng1, lat2, lng2 = map(np.radians, (lat1, lng1, lat2, lng2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2)
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def build_items(t, orders):
    products = t["products"].merge(
        t["translation"], on="product_category_name", how="left", validate="many_to_one"
    )
    untranslated = (products["product_category_name"].notna()
                    & products["product_category_name_english"].isna())
    log("products:untranslated", untranslated.sum(),
        "no English category, original name kept")
    log("products:no_category", products["product_category_name"].isna().sum(),
        "missing category set to 'unknown'")
    products["category"] = (
        products["product_category_name_english"]
        .fillna(products["product_category_name"])
        .fillna("unknown")
    )

    # Zero or negative physical values are impossible: mark as missing
    size_cols = ["product_weight_g", "product_length_cm",
                 "product_height_cm", "product_width_cm"]
    for col in size_cols:
        bad = products[col] <= 0
        log(f"products:{col}", bad.sum(), "zero/negative value set to missing")
        products.loc[bad, col] = np.nan
    products["volume_cm3"] = (
        products["product_length_cm"]
        * products["product_height_cm"]
        * products["product_width_cm"]
    )

    items = t["items"][t["items"]["order_id"].isin(orders["order_id"])].copy()
    items = keep(items, (items["price"] >= 0) & (items["freight_value"] >= 0),
                 "items:negative_money", "negative price/freight rows removed")

    items = items.merge(
        products[["product_id", "category", "product_weight_g", "volume_cm3"]],
        on="product_id", how="left", validate="many_to_one",
    )
    items = items.merge(
        t["sellers"][["seller_id", "seller_zip_code_prefix", "seller_state"]],
        on="seller_id", how="left", validate="many_to_one",
    )
    items = items.merge(
        orders[["order_id", "customer_id"]],
        on="order_id", how="left", validate="many_to_one",
    )
    items = items.merge(
        t["customers"][["customer_id", "customer_zip_code_prefix"]],
        on="customer_id", how="left", validate="many_to_one",
    )

    geo = zip_locations(t["geo"])
    for who in ("seller", "customer"):
        items[f"{who}_zip"] = items[f"{who}_zip_code_prefix"].str.zfill(5)
        items = items.merge(
            geo.rename(columns={"zip": f"{who}_zip",
                                "lat": f"{who}_lat", "lng": f"{who}_lng"}),
            on=f"{who}_zip", how="left", validate="many_to_one",
        )
    items["distance_km"] = haversine_km(
        items["seller_lat"], items["seller_lng"],
        items["customer_lat"], items["customer_lng"],
    )
    return items


def aggregate_items(items):
    """One row per order. Main item = highest price item."""
    items = items.sort_values(["order_id", "price", "order_item_id"],
                              ascending=[True, False, True])
    main = items.drop_duplicates("order_id")[
        ["order_id", "seller_id", "seller_state", "category"]
    ].rename(columns={"seller_id": "main_seller_id",
                      "seller_state": "main_seller_state",
                      "category": "main_category"})
    agg = items.groupby("order_id", as_index=False).agg(
        n_items=("order_item_id", "count"),
        n_sellers=("seller_id", "nunique"),
        total_price=("price", "sum"),
        total_freight=("freight_value", "sum"),
        total_weight_g=("product_weight_g", "sum"),
        total_volume_cm3=("volume_cm3", "sum"),
        max_distance_km=("distance_km", "max"),
    )
    # A partial sum would be misleading: missing if any item is missing
    for source, target in [("product_weight_g", "total_weight_g"),
                           ("volume_cm3", "total_volume_cm3")]:
        bad_ids = items.loc[items[source].isna(), "order_id"]
        agg.loc[agg["order_id"].isin(bad_ids), target] = np.nan
    return agg.merge(main, on="order_id", validate="one_to_one")


def aggregate_payments(payments):
    p = payments.copy()
    p = keep(p, p["payment_value"] >= 0,
             "payments:negative", "negative payment rows removed")
    p = p.sort_values(["order_id", "payment_value", "payment_sequential"],
                      ascending=[True, False, True])
    main = p.drop_duplicates("order_id")[["order_id", "payment_type"]]
    agg = p.groupby("order_id", as_index=False).agg(
        n_payment_types=("payment_type", "nunique"),
        max_installments=("payment_installments", "max"),
        payment_value=("payment_value", "sum"),
    )
    return agg.merge(main, on="order_id", validate="one_to_one")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    tables = load_tables()
    write_overview(tables)
    tables = drop_duplicates(tables)
    raw_orders = len(tables["orders"])

    orders = build_orders(tables["orders"])
    item_features = aggregate_items(build_items(tables, orders))
    payment_features = aggregate_payments(tables["payments"])

    df = keep(orders, orders["order_id"].isin(item_features["order_id"]),
              "orders:no_items", "orders without valid items removed")
    df = df.merge(item_features, on="order_id", how="left", validate="one_to_one")
    df = df.merge(payment_features, on="order_id", how="left", validate="one_to_one")
    log("orders:no_payment", df["payment_type"].isna().sum(),
        "no payment record, type set to 'unknown'")
    df["payment_type"] = df["payment_type"].fillna("unknown")
    df = df.merge(
        tables["customers"][["customer_id", "customer_state"]],
        on="customer_id", how="left", validate="many_to_one",
    )

    purchase = df["order_purchase_timestamp"]
    df["estimated_days"] = (
        df["order_estimated_delivery_date"].dt.normalize() - purchase.dt.normalize()
    ).dt.days
    df["purchase_month"] = purchase.dt.month
    df["purchase_weekday"] = purchase.dt.weekday
    df["estimated_month"] = df["order_estimated_delivery_date"].dt.month
    df["estimated_weekday"] = df["order_estimated_delivery_date"].dt.weekday

    # Keep only information known at order time (+ id, time, label)
    columns = [
        "order_id", "order_purchase_timestamp",
        "main_seller_id", "main_seller_state", "customer_state", "main_category",
        "n_items", "n_sellers", "total_price", "total_freight",
        "total_weight_g", "total_volume_cm3", "max_distance_km",
        "payment_type", "n_payment_types", "max_installments", "payment_value",
        "estimated_days", "purchase_month", "purchase_weekday",
        "estimated_month", "estimated_weekday", "late",
    ]
    df = df[columns].sort_values(["order_purchase_timestamp", "order_id"])

    assert len(df) > 0, "final data is empty"
    assert df["order_id"].is_unique, "order_id is not unique"
    assert df["late"].isin([0, 1]).all(), "bad label"
    assert "order_delivered_customer_date" not in df.columns, "leakage"

    df.to_csv(OUT / "orders_clean.csv", index=False)

    report = [
        "# Data quality report", "",
        f"- raw orders (after exact duplicates): {raw_orders}",
        f"- final orders: {len(df)}",
        f"- removed orders: {raw_orders - len(df)}",
        f"- late orders: {df['late'].sum()} ({df['late'].mean():.2%})",
        f"- purchase date range: {df['order_purchase_timestamp'].min()} to "
        f"{df['order_purchase_timestamp'].max()}",
        "", "## Cleaning log", "",
        "| step | count | reason |", "|---|---|---|",
    ]
    report += [f"| {s} | {c} | {r} |" for s, c, r in quality_log]
    report += ["", "## Missing values in final data", "",
               "Left as missing; impute in step 3 using train data only.", "",
               "| column | missing |", "|---|---|"]
    report += [f"| {c} | {n} |" for c, n in df.isna().sum().items() if n]
    (REPORTS / "data_quality.md").write_text("\n".join(report), encoding="utf-8")

    print(f"\nDONE: {len(df)} orders, late rate {df['late'].mean():.2%}")
    print("Saved: data/processed/orders_clean.csv")
    print("Saved: reports/data_overview.md, reports/data_quality.md")


if __name__ == "__main__":
    main()