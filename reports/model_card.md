# Model card: DelayLens

## Use
Estimates at order time the risk that an order arrives after the estimated date.
It supports follow-up decisions. It must not be used to punish sellers automatically.

## Model
D: gradient boosting. Parameters: {"learning_rate": 0.02, "max_iter": 300, "max_leaf_nodes": 15}

## Data
Olist Brazilian E-Commerce (CC BY-NC-SA 4.0). Delivered orders only.
Train: 57317 orders, late 6.60%.
Validation: 20550 orders, late 10.11%.

## Validation result
PR-AUC 0.2323, recall 37.02%, precision 25.81%.
Threshold 0.0938, chosen with cost 5:1 (an assumption).
Model, parameters and threshold were chosen on validation, so these numbers are optimistic.

## Top features (permutation importance)
- customer_state: 0.0847
- main_seller_id: 0.0369
- estimated_days: 0.0348
- estimated_month: 0.0284
- max_distance_km: 0.0128
- total_freight: 0.0125
- total_price: 0.0059
- main_category: 0.0051

## Limits
- Old data from one country, so it may not generalize.
- Only delivered orders: canceled or lost orders are not covered.
- Importance and per-order reasons show model behaviour, not causes.
- Probabilities were not separately calibrated.
