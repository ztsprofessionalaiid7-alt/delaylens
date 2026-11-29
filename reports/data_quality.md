# Data quality report

- raw orders (after exact duplicates): 99441
- final orders: 96470
- removed orders: 2971
- late orders: 6534 (6.77%)
- purchase date range: 2016-09-15 12:16:38 to 2018-08-29 15:00:37

## Cleaning log

| step | count | reason |
|---|---|---|
| duplicates:geo | 261831 | fully duplicated rows removed |
| orders:duplicate_id | 0 | repeated order_id removed |
| orders:status | 2963 | not delivered (canceled etc.) removed |
| orders:missing_date | 8 | missing purchase/delivery/estimate date removed |
| orders:impossible_date | 0 | delivery or estimate earlier than purchase removed |
| products:untranslated | 13 | no English category, original name kept |
| products:no_category | 610 | missing category set to 'unknown' |
| products:product_weight_g | 4 | zero/negative value set to missing |
| products:product_length_cm | 0 | zero/negative value set to missing |
| products:product_height_cm | 0 | zero/negative value set to missing |
| products:product_width_cm | 0 | zero/negative value set to missing |
| items:negative_money | 0 | negative price/freight rows removed |
| geo:outside_brazil | 33 | coordinates outside Brazil removed |
| geo:zip_rows | 719289 | extra rows merged (median per zip) |
| payments:negative | 0 | negative payment rows removed |
| orders:no_items | 0 | orders without valid items removed |
| orders:no_payment | 1 | no payment record, type set to 'unknown' |

## Missing values in final data

Left as missing; impute in step 3 using train data only.

| column | missing |
|---|---|
| total_weight_g | 22 |
| total_volume_cm3 | 16 |
| max_distance_km | 477 |
| n_payment_types | 1 |
| max_installments | 1 |
| payment_value | 1 |