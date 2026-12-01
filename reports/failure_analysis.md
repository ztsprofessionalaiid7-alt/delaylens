# Failure analysis on hidden (groups with 100+ orders)

## By customer_state

| group | orders | late | missed late | recall | precision |
|---|---|---|---|---|---|
| SP | 8611 | 405 | 228 | 43.7% | 14.2% |
| RJ | 2126 | 68 | 59 | 13.2% | 6.6% |
| MG | 2058 | 21 | 20 | 4.8% | 3.7% |
| RS | 905 | 18 | 15 | 16.7% | 37.5% |
| PR | 947 | 16 | 14 | 12.5% | 14.3% |
| BA | 602 | 27 | 13 | 51.9% | 5.8% |
| DF | 455 | 13 | 12 | 7.7% | 25.0% |
| ES | 348 | 14 | 12 | 14.3% | 11.1% |
| MS | 133 | 13 | 12 | 7.7% | 100.0% |
| GO | 334 | 9 | 9 | 0.0% | 0.0% |

## By purchase_month

| group | orders | late | missed late | recall | precision |
|---|---|---|---|---|---|
| 8 | 6351 | 393 | 222 | 43.5% | 13.6% |
| 7 | 6156 | 208 | 143 | 31.2% | 9.4% |
| 6 | 6096 | 71 | 62 | 12.7% | 4.5% |

## By seller_seen_in_train

| group | orders | late | missed late | recall | precision |
|---|---|---|---|---|---|
| True | 13068 | 444 | 311 | 30.0% | 10.8% |
| False | 5535 | 228 | 116 | 49.1% | 12.1% |

## By distance_km

| group | orders | late | missed late | recall | precision |
|---|---|---|---|---|---|
| (-1.0, 154.056] | 5051 | 335 | 179 | 46.6% | 13.8% |
| (758.316, inf] | 4759 | 149 | 98 | 34.2% | 7.5% |
| (154.056, 413.278] | 4424 | 94 | 73 | 22.3% | 14.0% |
| (413.278, 758.316] | 4290 | 86 | 69 | 19.8% | 9.6% |
