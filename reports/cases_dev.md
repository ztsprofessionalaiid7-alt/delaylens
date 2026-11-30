# dev cases: 20/20 passed

| id | tag | check | expected | result | note |
|---|---|---|---|---|---|
| c01 | data | canceled_order | removed; logged under orders:status | pass |  |
| c02 | data | missing_delivery_date | removed; logged under orders:missing_date | pass |  |
| c03 | data | duplicate_order_row | exactly one row kept | pass |  |
| c04 | data | zero_weight_product | total_weight_g is missing, order kept | pass |  |
| c05 | data | multiple_items | one row; total_price equals sum of item prices | pass |  |
| c09 | leakage | no_forbidden_in_features | test passes: column not in FEATURES | pass |  |
| c10 | leakage | target_not_in_features | test passes: column not in FEATURES | pass |  |
| c11 | leakage | id_and_timestamp_not_in_features | test passes: column not in FEATURES | pass |  |
| c13 | valid_input | predict | HTTP 200 with prediction and probability | pass | HTTP 200, warnings: 0 |
| c14 | valid_input | predict | HTTP 200 with prediction and probability | pass | HTTP 200, warnings: 0 |
| c15 | valid_input | predict | HTTP 200 with prediction and probability | pass | HTTP 200, warnings: 0 |
| c16 | valid_input | predict | HTTP 200 with prediction and probability | pass | HTTP 200, warnings: 0 |
| c19 | bad_input | missing_total_freight | HTTP 422, clear error, no crash | pass | HTTP 422 |
| c20 | bad_input | wrong_type_n_items | HTTP 422, clear error, no crash | pass | HTTP 422 |
| c21 | bad_input | negative_freight | HTTP 422, clear error, no crash | pass | HTTP 422 |
| c24 | unseen | new_seller | HTTP 200 with warning, no crash | pass | HTTP 200, warnings: 1 |
| c25 | unseen | new_category | HTTP 200 with warning, no crash | pass | HTTP 200, warnings: 1 |
| c26 | unseen | new_state | HTTP 200 with warning, no crash | pass | HTTP 200, warnings: 1 |
| c28 | extreme | huge_weight | HTTP 200 with warning, no crash | pass | HTTP 200, warnings: 1 |
| c29 | extreme | huge_distance | HTTP 200 with warning, no crash | pass | HTTP 200, warnings: 1 |