# DelayLens: late delivery risk at order time

DelayLens estimates, when an order is placed, the risk that it will arrive after the estimated delivery date. It is a portfolio project built on historical Brazilian e-commerce data.

- Live dashboard: https://delaylens.streamlit.app (free hosting, may need a moment to wake up)
- Demo video: https://drive.google.com/file/d/1Dw15KAK-cVDcCrnyRfKfArwiUWlLyb2X/view?usp=drivesdk

## Result summary

On the hidden test period (June to August 2018):

- The model ranked late orders better than the baselines: PR-AUC 0.1019, against 0.0488 for a simple rule and 0.0361 for predicting every order on time.
- PR-AUC and precision were much lower than on validation (0.2323 to 0.1019, and 25.81% to 11.40%).
- **At the chosen threshold the model did not save cost.** Under the assumed costs, using it cost 4040, while flagging nothing cost 3360.

This model is not ready for business decisions.

## Problem

A seller or operations team could follow up on risky orders early, if the risk were known at order time. The model uses only information assumed to be available when the order is placed.

**Label:** an order is late if its delivery calendar date is after its estimated delivery date. Delivery later on the estimated day itself is not late.

## Data source and license

Dataset: Brazilian E-Commerce Public Dataset by Olist
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

License: CC BY-NC-SA 4.0
https://creativecommons.org/licenses/by-nc-sa/4.0/

Changes: tables were cleaned, joined and aggregated for this project. The dashboard CSV files and the model file are derived from this data.

Use: non-commercial portfolio project.

## Data preparation

- 99,441 raw orders, 96,470 kept. Removed: 2,963 not delivered and 8 with a missing date.
- 6,534 late orders (6.77%) across all periods.
- Item and payment rows are aggregated to one row per order. The main item is the highest priced item. The main payment type is the one with the highest value.
- Distance is the straight line distance between seller and customer zip prefix locations. For several items, the largest distance is used.
- Missing numbers: median imputation fitted on train for logistic regression; gradient boosting handles them directly.

Details: [data quality report](reports/data_quality.md), [data overview](reports/data_overview.md).

## Features

20 features: seller and seller state, customer state, product category, item and seller counts, price, freight, weight, volume, distance, payment type, payment counts, installments and value, promised delivery days, and purchase and estimated month and weekday.

Assumption: item, payment and estimated delivery date information is final when the order is placed. The dataset does not prove this.

## Excluded columns (leakage control)

| column | reason |
|---|---|
| late | target label |
| order_status | final status is known after the order |
| order_approved_at | happens after the order is placed |
| order_delivered_carrier_date | happens after the order is placed |
| order_delivered_customer_date | actual delivery date, defines the label |
| shipping_limit_date | may not be fixed at order time |
| review_score | written after the order |
| review_comment_title | written after the order |
| review_comment_message | written after the order |
| review_creation_date | happens after the order |
| review_answer_timestamp | happens after the order |

`order_id` is only an identifier. `order_purchase_timestamp` is used only for the time split.

## Time split

| set | purchase dates | orders | share | late rate |
|---|---|---|---|---|
| train | 2016-09-15 to 2018-02-28 | 57,317 | 59.4% | 6.60% |
| validation | 2018-03-01 to 2018-05-31 | 20,550 | 21.3% | 10.11% |
| hidden | 2018-06-01 to 2018-08-29 | 18,603 | 19.3% | 3.61% |

The split is by time, so the model is tested on orders placed after the ones it learned from.

## Models and validation results

A missed late order is assumed to cost 5 and a false alarm 1. This ratio is an assumption, not a measured business cost.

| model | PR-AUC | recall | precision | flagged | cost |
|---|---|---|---|---|---|
| A: all on time | 0.1011 | 0.00% | 0.00% | 0.00% | 10385 |
| B: simple rule (distance / promised days) | 0.1940 | 26.53% | 22.82% | 11.75% | 9494 |
| C: logistic regression | 0.2102 | 45.84% | 22.06% | 21.00% | 8989 |
| D: gradient boosting (chosen) | 0.2323 | 37.02% | 25.81% | 14.50% | 8751 |

PR-AUC is used because late orders are rare.

Model D had the highest PR-AUC and the lowest cost. Model C had higher recall. Four gradient boosting settings were tried. The model, its parameters and the threshold (0.0938) were all chosen on validation, so these numbers are optimistic.

![Validation cost by threshold](reports/threshold_cost.png)

Top features by permutation importance on validation: customer_state, main_seller_id, estimated_days, estimated_month, max_distance_km. This shows model behaviour, not causes.

## Hidden test (run once)

The code was committed before the hidden run and was not changed after it. The model file was git-ignored at that time and was added in a later commit; [the run log](reports/runs.csv) records a single training run, on 30 November 2026.

Hidden labels were not used to choose features, model or threshold. Step 1 summaries cover all periods, and some test case inputs were sampled from hidden orders.

| measure | validation | hidden | change |
|---|---|---|---|
| late rate (PR-AUC of all on time) | 10.11% | 3.61% | -6.49 points |
| model PR-AUC | 0.2323 | 0.1019 | -0.1304 |
| simple rule PR-AUC | 0.1940 | 0.0488 | -0.1452 |
| recall | 37.02% | 36.46% | -0.57 points |
| precision | 25.81% | 11.40% | -14.41 points |
| orders flagged | 14.50% | 11.56% | -2.94 points |
| cost with model | 8751 | 4040 | |
| cost when flagging nothing | 10385 | 3360 | |

- PR-AUC divided by late rate was 2.30 on validation and 2.82 on hidden. This does not mean the model improved: its PR-AUC fell, and the late rate fell even more.
- The model caught 245 of 672 late orders and raised 1,905 false alarms.
- With 5:1 costs, flagging pays off only if more than about 16.7% of flagged orders are late. Hidden precision was 11.40%, so the cost was 680 (about 20%) higher than flagging nothing.
- The threshold was not changed after seeing this result.

## Failure analysis (hidden)

| purchase month | orders | late | missed | recall | precision |
|---|---|---|---|---|---|
| June | 6096 | 71 | 62 | 12.7% | 4.5% |
| July | 6156 | 208 | 143 | 31.2% | 9.4% |
| August | 6351 | 393 | 222 | 43.5% | 13.6% |

| seller seen in train | orders | late | missed | recall | precision |
|---|---|---|---|---|---|
| yes | 13068 | 444 | 311 | 30.0% | 10.8% |
| no | 5535 | 228 | 116 | 49.1% | 12.1% |

| distance (km) | orders | late | missed | recall | precision |
|---|---|---|---|---|---|
| up to 154 | 5051 | 335 | 179 | 46.6% | 13.8% |
| 154 to 413 | 4424 | 94 | 73 | 22.3% | 14.0% |
| 413 to 758 | 4290 | 86 | 69 | 19.8% | 9.6% |
| over 758 | 4759 | 149 | 98 | 34.2% | 7.5% |

79 orders without a distance are not in the distance table.

By customer state, SP had the most missed late orders (228 of 405). MG missed 20 of 21 and GO missed 9 of 9. Many states have very few late orders, so their percentages are unreliable (for example, the 100% precision in MS is based on very few flags). These tables show where the model failed, not why. [Full tables](reports/failure_analysis.md).

## Drift (validation to hidden)

Population Stability Index (PSI), rule of thumb: below 0.1 small, 0.1 to 0.25 medium, above 0.25 large.

| feature | PSI |
|---|---|
| estimated_month | 7.581 |
| purchase_month | 2.913 |
| estimated_days | 0.195 |
| main_seller_id | 0.091 |

The other features were below 0.05. Month features shift by design because the periods differ. I did not test whether any of these shifts caused the performance drop. [Full table](reports/drift.md).

## Tests

- 21 automated tests (data rules, leakage, API), all passed.
- 30 pipeline and API cases: 30 of 30 passed (development 20 of 20, hidden 10 of 10).

| case type | development | hidden |
|---|---|---|
| data cleaning | 5 | 3 |
| leakage | 3 | 1 |
| valid input | 4 | 2 |
| bad input | 3 | 2 |
| unseen value | 3 | 1 |
| extreme value | 2 | 1 |

17 cases are marked as real and 13 as synthetic (constructed). The three development leakage cases are checks on the feature list. All cases were written within this project and committed to the repository before the final run; the hidden ones were run once at the end. They check expected behaviour. **Passing them says nothing about prediction accuracy.**

## API

FastAPI service. It runs locally or in Docker.

- `GET /health`
- `POST /predict` returns the late probability, a flag, the threshold, warnings (unseen, missing or outside training range values) and the top 5 reasons.

Invalid input and extra fields (such as the actual delivery date) are rejected with HTTP 422. Reasons show how the probability changes when one value is replaced by a typical training value.

Example request body:

```json
{
  "main_seller_id": "unknown-seller", "main_seller_state": "SP",
  "customer_state": "RJ", "main_category": "toys",
  "n_items": 1, "n_sellers": 1, "total_price": 100, "total_freight": 15,
  "total_weight_g": 500, "total_volume_cm3": 4000, "max_distance_km": 350,
  "payment_type": "credit_card", "n_payment_types": 1,
  "max_installments": 2, "payment_value": 115, "estimated_days": 20,
  "purchase_month": 3, "purchase_weekday": 1,
  "estimated_month": 4, "estimated_weekday": 0
}
```

## Dashboard

Streamlit dashboard for the validation period (March to May 2018): seller level average risk, actual late rate, and reasons for the 200 riskiest orders. Because it shows validation data, it looks better than the hidden test result.

## Run locally (Windows PowerShell, Python 3.13)

```powershell
git clone https://github.com/ztsprofessionalaiid7-alt/delaylens.git
cd delaylens
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q tests
uvicorn api:app --app-dir src
```

Then open http://127.0.0.1:8000/docs

Dashboard:

```powershell
pip install -r dashboard\requirements.txt
streamlit run dashboard\app.py
```

Docker:

```powershell
docker build -t delaylens .
docker run --rm -p 8000:8000 delaylens
```

To rebuild from raw data, put the Kaggle CSV files in `data\raw`, then run `python src\prepare_data.py`. The saved split is protected: delete `reports\split_info.json` before running `python src\split_data.py`, then `python src\train.py`. Rebuilding overwrites the model and some reports.

## Limitations

- Old data (2016 to 2018) from one country; it may not generalize.
- Only delivered orders are used. Late orders still undelivered when the data ends are missing, which may lower the late rate in the most recent months.
- Rare sellers and categories are grouped together by the encoder.
- Probabilities were not calibrated.
- The 5:1 cost ratio is an assumption.
- Performance changed strongly over time. Real use would need monitoring, retraining and a threshold reviewed on newer data, followed by a new untouched test.
- Risk scores must not be used to penalize sellers automatically.

## Tools

Python, pandas, NumPy, scikit-learn, joblib, matplotlib, FastAPI, Pydantic, Uvicorn, pytest, Docker, Streamlit.

More: [model card](reports/model_card.md).
