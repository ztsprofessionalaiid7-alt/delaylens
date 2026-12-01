# hidden cases: 10/10 passed

| id | tag | check | expected | result | note |
|---|---|---|---|---|---|
| c06 | data | not_delivered_order | removed; logged under orders:status | pass |  |
| c07 | data | multiple_payments | one row; payment_value equals sum of payments | pass |  |
| c08 | data | delivery_before_purchase | removed; logged under orders:impossible_date | pass |  |
| c12 | leakage | post_order_field_in_api | HTTP 422 | pass | HTTP 422 |
| c17 | valid_input | predict | HTTP 200 with prediction and probability | pass | HTTP 200, warnings: 0 |
| c18 | valid_input | predict | HTTP 200 with prediction and probability | pass | HTTP 200, warnings: 0 |
| c22 | bad_input | missing_customer_state | HTTP 422, clear error, no crash | pass | HTTP 422 |
| c23 | bad_input | negative_weight | HTTP 422, clear error, no crash | pass | HTTP 422 |
| c27 | unseen | new_seller | HTTP 200 with warning, no crash | pass | HTTP 200, warnings: 1 |
| c30 | extreme | huge_estimated_days | HTTP 200 with warning, no crash | pass | HTTP 200, warnings: 1 |