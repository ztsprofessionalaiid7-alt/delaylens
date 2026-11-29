# Data overview

## orders (olist_orders_dataset.csv)
- rows: 99441
- columns: 8
- fully duplicated rows: 0

| column | type | missing | unique |
|---|---|---|---|
| order_id | str | 0 | 99441 |
| customer_id | str | 0 | 99441 |
| order_status | str | 0 | 8 |
| order_purchase_timestamp | str | 0 | 98875 |
| order_approved_at | str | 160 | 90733 |
| order_delivered_carrier_date | str | 1783 | 81018 |
| order_delivered_customer_date | str | 2965 | 95664 |
| order_estimated_delivery_date | str | 0 | 459 |

## items (olist_order_items_dataset.csv)
- rows: 112650
- columns: 7
- fully duplicated rows: 0

| column | type | missing | unique |
|---|---|---|---|
| order_id | str | 0 | 98666 |
| order_item_id | int64 | 0 | 21 |
| product_id | str | 0 | 32951 |
| seller_id | str | 0 | 3095 |
| shipping_limit_date | str | 0 | 93318 |
| price | float64 | 0 | 5968 |
| freight_value | float64 | 0 | 6999 |

## payments (olist_order_payments_dataset.csv)
- rows: 103886
- columns: 5
- fully duplicated rows: 0

| column | type | missing | unique |
|---|---|---|---|
| order_id | str | 0 | 99440 |
| payment_sequential | int64 | 0 | 29 |
| payment_type | str | 0 | 5 |
| payment_installments | int64 | 0 | 24 |
| payment_value | float64 | 0 | 29077 |

## customers (olist_customers_dataset.csv)
- rows: 99441
- columns: 5
- fully duplicated rows: 0

| column | type | missing | unique |
|---|---|---|---|
| customer_id | str | 0 | 99441 |
| customer_unique_id | str | 0 | 96096 |
| customer_zip_code_prefix | str | 0 | 14994 |
| customer_city | str | 0 | 4119 |
| customer_state | str | 0 | 27 |

## sellers (olist_sellers_dataset.csv)
- rows: 3095
- columns: 4
- fully duplicated rows: 0

| column | type | missing | unique |
|---|---|---|---|
| seller_id | str | 0 | 3095 |
| seller_zip_code_prefix | str | 0 | 2246 |
| seller_city | str | 0 | 611 |
| seller_state | str | 0 | 23 |

## products (olist_products_dataset.csv)
- rows: 32951
- columns: 9
- fully duplicated rows: 0

| column | type | missing | unique |
|---|---|---|---|
| product_id | str | 0 | 32951 |
| product_category_name | str | 610 | 73 |
| product_name_lenght | float64 | 610 | 66 |
| product_description_lenght | float64 | 610 | 2960 |
| product_photos_qty | float64 | 610 | 19 |
| product_weight_g | float64 | 2 | 2204 |
| product_length_cm | float64 | 2 | 99 |
| product_height_cm | float64 | 2 | 102 |
| product_width_cm | float64 | 2 | 95 |

## geo (olist_geolocation_dataset.csv)
- rows: 1000163
- columns: 5
- fully duplicated rows: 261831

| column | type | missing | unique |
|---|---|---|---|
| geolocation_zip_code_prefix | str | 0 | 19015 |
| geolocation_lat | float64 | 0 | 717372 |
| geolocation_lng | float64 | 0 | 717615 |
| geolocation_city | str | 0 | 8011 |
| geolocation_state | str | 0 | 27 |

## translation (product_category_name_translation.csv)
- rows: 71
- columns: 2
- fully duplicated rows: 0

| column | type | missing | unique |
|---|---|---|---|
| product_category_name | str | 0 | 71 |
| product_category_name_english | str | 0 | 71 |

## Table relationships
- orders.customer_id -> customers.customer_id
- items.order_id -> orders.order_id (many items per order)
- payments.order_id -> orders.order_id (many payments per order)
- items.product_id -> products.product_id
- items.seller_id -> sellers.seller_id
- zip code prefix -> geo (many rows per zip)
- products.product_category_name -> translation