"""Feature list and leakage list. Used by model, API and tests."""
FEATURES = [
    "main_seller_id", "main_seller_state", "customer_state", "main_category",
    "n_items", "n_sellers", "total_price", "total_freight",
    "total_weight_g", "total_volume_cm3", "max_distance_km",
    "payment_type", "n_payment_types", "max_installments", "payment_value",
    "estimated_days", "purchase_month", "purchase_weekday",
    "estimated_month", "estimated_weekday",
]
TARGET = "late"
NOT_FEATURES = {
    "order_id": "identifier only",
    "order_purchase_timestamp": "used only for time split",
}
FORBIDDEN = {
    "late": "target label",
    "order_status": "final status is known after the order",
    "order_approved_at": "happens after the order is placed",
    "order_delivered_carrier_date": "happens after the order is placed",
    "order_delivered_customer_date": "actual delivery date, defines the label",
    "shipping_limit_date": "excluded: may not be fixed at order time",
    "review_score": "written after the order",
    "review_comment_title": "written after the order",
    "review_comment_message": "written after the order",
    "review_creation_date": "happens after the order",
    "review_answer_timestamp": "happens after the order",
}