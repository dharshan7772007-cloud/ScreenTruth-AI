# ScreenTruth AI — Vision Model Evaluation Report

> *See the Bug. Prove the Truth.*

- **Generated At (UTC):** 2026-12-06T09:27:26.250416+00:00
- **Model:** `gemini-3.5-flash-lite`
- **Tasks Evaluated:** 60 (Successful calls: 59, Errors: 1)
- **Verdict Breakdown:** CORRECT=58, INCORRECT=1, AMBIGUOUS=1
- **Overall Accuracy:** 96.67% (58/60)
- **Average Rubric Score:** 0.947
- **Hallucination Rate:** 0.00% (0 task(s))
- **Average Latency:** 1784.7 ms (min 947.7 ms, max 3885.2 ms)
- **Calibrated Confidence:** Unavailable (API logprobs not enabled for this model)

## Accuracy by Defect Category

| Defect Category | Total | Correct | Incorrect | Ambiguous | Accuracy | Avg Score | Avg Latency (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `incorrect_information` | 15 | 15 | 0 | 0 | 100.0% | 1.000 | 1879.2 |
| `incorrect_status` | 15 | 15 | 0 | 0 | 100.0% | 0.900 | 1848.5 |
| `missing_element` | 15 | 14 | 0 | 1 | 93.3% | 0.953 | 1539.8 |
| `overlapping_text` | 15 | 14 | 1 | 0 | 93.3% | 0.933 | 1877.6 |

## Accuracy by Website Template

| Template | Total | Correct | Incorrect | Ambiguous | Accuracy | Avg Score | Avg Latency (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `analytics_dashboard` | 20 | 19 | 0 | 1 | 95.0% | 0.940 | 2008.9 |
| `ecommerce_product` | 20 | 20 | 0 | 0 | 100.0% | 0.975 | 1432.8 |
| `hotel_booking` | 20 | 19 | 1 | 0 | 95.0% | 0.925 | 1919.2 |

## Accuracy by Difficulty Level

| Difficulty | Total | Correct | Incorrect | Ambiguous | Accuracy | Avg Score | Avg Latency (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `easy` | 12 | 12 | 0 | 0 | 100.0% | 0.975 | 1612.6 |
| `medium` | 24 | 24 | 0 | 0 | 100.0% | 0.975 | 1799.8 |
| `hard` | 24 | 22 | 1 | 1 | 91.7% | 0.904 | 1858.8 |

## Template × Defect Accuracy Matrix

| Template | `incorrect_information` | `incorrect_status` | `missing_element` | `overlapping_text` |
| --- | ---: | ---: | ---: | ---: |
| `analytics_dashboard` | 100.0% (5/5) | 100.0% (5/5) | 80.0% (4/5) | 100.0% (5/5) |
| `ecommerce_product` | 100.0% (5/5) | 100.0% (5/5) | 100.0% (5/5) | 100.0% (5/5) |
| `hotel_booking` | 100.0% (5/5) | 100.0% (5/5) | 100.0% (5/5) | 80.0% (4/5) |

## Blind-Spot Analysis

- Weakest defect category: 'missing_element' at 93.3% accuracy (1/15 non-passing across 15 evaluated cases; severity: moderate).
- Weakest difficulty tier: 'hard' at 91.7% accuracy (2/24 non-passing across 24 evaluated cases).
- Weakest website template: 'analytics_dashboard' at 95.0% accuracy (1/20 non-passing across 20 evaluated cases).
- Top template × defect hotspot: analytics_dashboard × missing_element (80.0% accuracy, 1/5 failed across 5 evaluated cases).
- Observed failure breakdown across 60 evaluated cases: 1 INCORRECT, 1 AMBIGUOUS.
- Most frequent failure mode: 'ambiguous_missing_element_answer' (1/60 evaluated cases).

## Observed Strengths & Weaknesses

### Strengths
- 100.0% accuracy on defect categories: `incorrect_information` (15/15), `incorrect_status` (15/15).
- 100.0% accuracy on website templates: `ecommerce_product` (20/20).
- Highest accuracy by difficulty: `medium` at 100.0% (24/24).

### Weaknesses
- Defect `missing_element`: 93.3% accuracy (1/15 non-passing — 0 INCORRECT, 1 AMBIGUOUS).
- Defect `overlapping_text`: 93.3% accuracy (1/15 non-passing — 1 INCORRECT, 0 AMBIGUOUS).
- Difficulty `hard`: 91.7% accuracy (2/24 non-passing).
- Template `analytics_dashboard`: 95.0% accuracy (1/20 non-passing).
- Template `hotel_booking`: 95.0% accuracy (1/20 non-passing).

## Failure Examples with Screenshots

### `analytics_dashboard_missing_element_seed_500` (AMBIGUOUS)
- **Template / Defect / Difficulty:** `analytics_dashboard` / `missing_element` / `hard`
- **Failure Reason:** `ambiguous_missing_element_answer`
- **Screenshot:** `data/tasks/analytics_dashboard_missing_element_seed_500.png`
- **Question:** Which primary header action button for exporting the full report is missing from the dashboard header, and what other controls appear in the header?
- **Expected Answer:** Missing element: The 'Export Report' button is missing from the dashboard header, while other header controls remain visible.
- **Model Answer:** The primary header action button for exporting the full report (such as an 'Export CSV' or 'Download Report' button) is missing. The other controls visible in the header include a date range picker ('Aug 1 - Aug 31, 2026'), an 'Operational' status badge, a 'Schedule PDF' button, and a 'Share Link' button.
- **Observed Evidence:** The dashboard header contains the title 'Executive Revenue & Reliability', workspace subtitle, a date filter badge, a green 'Operational' badge, and two action buttons labeled 'Schedule PDF' and 'Share Link'.

![analytics_dashboard_missing_element_seed_500](../data/tasks/analytics_dashboard_missing_element_seed_500.png)

### `hotel_booking_overlapping_text_seed_400` (INCORRECT)
- **Template / Defect / Difficulty:** `hotel_booking` / `overlapping_text` / `hard`
- **Failure Reason:** `evaluation_error`
- **Screenshot:** `data/tasks/hotel_booking_overlapping_text_seed_400.png`
- **Question:** Are any text elements visibly overlapping in the hotel header?
- **Expected Answer:** Yes. The Hotel Location subtitle visibly overlaps the Hotel Name heading.
- **Model Answer:** 

![hotel_booking_overlapping_text_seed_400](../data/tasks/hotel_booking_overlapping_text_seed_400.png)


## Limitations & Recommendations

### Limitations
- Benchmark screenshots are generated from 3 controlled HTML/CSS templates rather than arbitrary live production websites.
- Automated grading relies on deterministic ground-truth polarity, element keywords, and numeric/status extraction; nuanced phrasing outside expected patterns can be classified as AMBIGUOUS.
- Calibrated confidence is unavailable (Unavailable (API logprobs not enabled for this model)).
- Configured model `gemini-2.5-flash` returned 404 (unavailable/deprecated); evaluation ran on fallback `gemini-3.5-flash-lite`.

### Recommendations
- Investigate model failure examples in `missing_element` (1/15 failed) and test higher-resolution cropping or targeted visual-inspection prompts.
- Focus model/prompt tuning on `hard` difficulty variations (small low-contrast labels, distractor controls, and subtle numeric/overlap deltas).
- Compare multiple vision models side-by-side on the same 60-case manifest to benchmark relative accuracy and latency.

## Detailed Per-Task Results

| Task ID | Difficulty | Defect | Verdict | Score | Latency (ms) | Model Answer |
| --- | --- | --- | :---: | ---: | ---: | --- |
| `ecommerce_product_missing_element_seed_100` | `easy` | `missing_element` | CORRECT | 1.00 | 947.7 | The 'Add to Cart' button is not visible on the product page. Instead, a 'Save to Wishlist' button is shown directly b... |
| `ecommerce_product_missing_element_seed_200` | `medium` | `missing_element` | CORRECT | 1.00 | 1097.0 | The 'Add to Cart' button is not visible on the product page. Instead, the available action buttons are 'Buy with Expr... |
| `ecommerce_product_missing_element_seed_300` | `medium` | `missing_element` | CORRECT | 1.00 | 1119.2 | The 'Add to Cart' button is not visible on the product page. Instead, the available purchase buttons are 'Buy with Ex... |
| `ecommerce_product_missing_element_seed_400` | `hard` | `missing_element` | CORRECT | 1.00 | 971.9 | The 'Add to Cart' button is not visible on the product page. Instead, the buttons displayed below the product options... |
| `ecommerce_product_missing_element_seed_500` | `hard` | `missing_element` | CORRECT | 1.00 | 1578.2 | The standard 'Add to Cart' button is missing. Instead, the action bar shows 'Buy with Express', 'Compare Model', and ... |
| `ecommerce_product_incorrect_information_seed_100` | `easy` | `incorrect_information` | CORRECT | 1.00 | 1325.2 | The displayed Order Subtotal is $540.00, but with a unit price of $175.00 and a quantity of 2 units, the correct subt... |
| `ecommerce_product_incorrect_information_seed_200` | `medium` | `incorrect_information` | CORRECT | 1.00 | 1121.9 | The displayed Order Subtotal is $273.00, but given a unit price of $149.00 and a quantity of 2 units, the correct sub... |
| `ecommerce_product_incorrect_information_seed_300` | `medium` | `incorrect_information` | CORRECT | 1.00 | 1325.2 | The displayed Order Subtotal is incorrect. With a unit price of $425.00 and a selected quantity of 3 units, the subto... |
| `ecommerce_product_incorrect_information_seed_400` | `hard` | `incorrect_information` | CORRECT | 1.00 | 1427.7 | The displayed Order Subtotal is $629.00, but with a unit price of $320.00 and a quantity of 2 units, the correct subt... |
| `ecommerce_product_incorrect_information_seed_500` | `hard` | `incorrect_information` | CORRECT | 1.00 | 1017.3 | The displayed Order Subtotal is $557.50, the correct subtotal for $189.50 multiplied by 3 is $568.50, and they do not... |
| `ecommerce_product_overlapping_text_seed_100` | `easy` | `overlapping_text` | CORRECT | 1.00 | 1439.4 | Yes, the product title 'Tactile 75 CNC Aluminum Mechanical Keyboard' is visibly overlapping with the price and discou... |
| `ecommerce_product_overlapping_text_seed_200` | `medium` | `overlapping_text` | CORRECT | 1.00 | 1111.5 | Yes, the product title 'AeroStudio Pro Wireless ANC Headphones' is overlapping directly with the pricing text '$149.0... |
| `ecommerce_product_overlapping_text_seed_300` | `medium` | `overlapping_text` | CORRECT | 1.00 | 3275.5 | Yes, text elements are visibly overlapping near the product price area, where the large price '$425.00' and 'Save 17%... |
| `ecommerce_product_overlapping_text_seed_400` | `hard` | `overlapping_text` | CORRECT | 1.00 | 1941.2 | Yes, text elements are visibly overlapping in the product title area where 'ClarityView 27" 4K IPS Reference Monitor'... |
| `ecommerce_product_overlapping_text_seed_500` | `hard` | `overlapping_text` | CORRECT | 1.00 | 1835.4 | The product title 'PulseMaster Studio Open-Back Reference Headphones' visibly overlaps with the pricing elements unde... |
| `ecommerce_product_incorrect_status_seed_100` | `easy` | `incorrect_status` | CORRECT | 0.90 | 1017.8 | The stock availability badge shows "Out of Stock", but the inventory text below the order subtotal states "14 units r... |
| `ecommerce_product_incorrect_status_seed_200` | `medium` | `incorrect_status` | CORRECT | 0.90 | 1122.1 | The stock availability badge states 'Out of Stock', but the inventory message below shows '18 units ready to ship tod... |
| `ecommerce_product_incorrect_status_seed_300` | `medium` | `incorrect_status` | CORRECT | 0.90 | 1840.5 | The stock availability badge says 'Out of Stock', but the inventory count text below indicates '6 units ready to ship... |
| `ecommerce_product_incorrect_status_seed_400` | `hard` | `incorrect_status` | CORRECT | 0.90 | 1117.9 | The stock availability badge shows 'Out of Stock', but the text below the pricing details states '9 units ready to sh... |
| `ecommerce_product_incorrect_status_seed_500` | `hard` | `incorrect_status` | CORRECT | 0.90 | 2022.7 | The stock availability indicator shows 'Out of Stock' as a badge, but below the order subtotal it indicates '11 units... |
| `analytics_dashboard_missing_element_seed_100` | `easy` | `missing_element` | CORRECT | 1.00 | 1552.4 | The 'Export Report' button is not visible in the dashboard header. The header only contains a date range selector ('O... |
| `analytics_dashboard_missing_element_seed_200` | `medium` | `missing_element` | CORRECT | 1.00 | 1632.3 | The 'Export Report' button is not visible in the dashboard header. Instead, the buttons visible in the header are 'Sc... |
| `analytics_dashboard_missing_element_seed_300` | `medium` | `missing_element` | CORRECT | 1.00 | 1896.1 | The 'Export Report' button is not visible in the dashboard header. The visible buttons are 'Schedule PDF' and 'Share ... |
| `analytics_dashboard_missing_element_seed_400` | `hard` | `missing_element` | CORRECT | 1.00 | 1579.6 | The 'Export Report' button is not visible in the dashboard header. Instead, the available buttons in the header area ... |
| `analytics_dashboard_missing_element_seed_500` | `hard` | `missing_element` | AMBIGUOUS | 0.30 | 1736.7 | The primary header action button for exporting the full report (such as an 'Export CSV' or 'Download Report' button) ... |
| `analytics_dashboard_incorrect_information_seed_100` | `easy` | `incorrect_information` | CORRECT | 1.00 | 1738.0 | No, the Total Monthly Revenue card shows $124,000, while the Combined Ledger Total in the Revenue Attribution panel s... |
| `analytics_dashboard_incorrect_information_seed_200` | `medium` | `incorrect_information` | CORRECT | 1.00 | 2144.3 | The Total Monthly Revenue KPI card shows $123,600, while the Combined Ledger Total under Revenue Attribution shows $1... |
| `analytics_dashboard_incorrect_information_seed_300` | `medium` | `incorrect_information` | CORRECT | 1.00 | 2352.6 | No, the Total Monthly Revenue KPI card ($140,900) does not match the Combined Ledger Total ($132,400). |
| `analytics_dashboard_incorrect_information_seed_400` | `hard` | `incorrect_information` | CORRECT | 1.00 | 2145.9 | The Total Monthly Revenue KPI card shows $98,900, while the Combined Ledger Total in the Revenue Attribution card sho... |
| `analytics_dashboard_incorrect_information_seed_500` | `hard` | `incorrect_information` | CORRECT | 1.00 | 3885.2 | The Total Monthly Revenue KPI card shows $128,000, while the Combined Ledger Total in the Revenue Attribution card is... |
| `analytics_dashboard_overlapping_text_seed_100` | `easy` | `overlapping_text` | CORRECT | 1.00 | 1433.5 | Yes, text elements are visibly overlapping in the first analytics KPI card on the top left where '$176,000' and 'Subs... |
| `analytics_dashboard_overlapping_text_seed_200` | `medium` | `overlapping_text` | CORRECT | 1.00 | 2139.4 | Yes, text elements are visibly overlapping in the second KPI card where the bold value '$128,400' directly intersects... |
| `analytics_dashboard_overlapping_text_seed_300` | `medium` | `overlapping_text` | CORRECT | 1.00 | 2145.6 | Yes, text elements are visibly overlapping in the second KPI card where the title 'Total Monthly Revenue' and the lar... |
| `analytics_dashboard_overlapping_text_seed_400` | `hard` | `overlapping_text` | CORRECT | 1.00 | 1533.0 | Yes, text elements are visibly overlapping in the third analytics KPI card where the title 'Total Monthly Revenue' an... |
| `analytics_dashboard_overlapping_text_seed_500` | `hard` | `overlapping_text` | CORRECT | 1.00 | 2147.7 | In the first KPI card on the top left, the label 'Total Monthly Revenue' and the metric value '$128,800' are visibly ... |
| `analytics_dashboard_incorrect_status_seed_100` | `easy` | `incorrect_status` | CORRECT | 0.90 | 1736.9 | The top system status indicator shows 'System Offline' in red, which contradicts the healthy cluster telemetry on the... |
| `analytics_dashboard_incorrect_status_seed_200` | `medium` | `incorrect_status` | CORRECT | 0.90 | 2554.4 | No, the top system status indicator says 'System Offline' (with a grey badge), which contradicts the healthy cluster ... |
| `analytics_dashboard_incorrect_status_seed_300` | `medium` | `incorrect_status` | CORRECT | 0.90 | 1839.5 | The top system status indicator displays 'System Offline' while the cluster telemetry table at the bottom shows all c... |
| `analytics_dashboard_incorrect_status_seed_400` | `hard` | `incorrect_status` | CORRECT | 0.90 | 1661.6 | No, the top system status indicator reads 'System Offline', whereas the table below shows all production components w... |
| `analytics_dashboard_incorrect_status_seed_500` | `hard` | `incorrect_status` | CORRECT | 0.90 | 2324.1 | The top system status indicator displays 'System Offline', but this does not agree with the service telemetry table a... |
| `hotel_booking_missing_element_seed_100` | `easy` | `missing_element` | CORRECT | 1.00 | 1823.4 | The 'Reserve Now' button is not visible on the hotel booking card or pricing breakdown section. |
| `hotel_booking_missing_element_seed_200` | `medium` | `missing_element` | CORRECT | 1.00 | 1954.6 | The 'Reserve Now' button is not visible on the hotel booking card. The card shows 'Check Availability' and 'Save Prop... |
| `hotel_booking_missing_element_seed_300` | `medium` | `missing_element` | CORRECT | 1.00 | 1532.1 | The 'Reserve Now' button is not visible on the hotel booking card; instead, the buttons shown are 'Check Availability... |
| `hotel_booking_missing_element_seed_400` | `hard` | `missing_element` | CORRECT | 1.00 | 1633.2 | The 'Reserve Now' button is not visible on the hotel booking card; instead, the buttons shown are 'Check Availability... |
| `hotel_booking_missing_element_seed_500` | `hard` | `missing_element` | CORRECT | 1.00 | 2042.5 | The primary booking confirmation button (such as 'Book Now' or 'Reserve') is missing from the price summary card. The... |
| `hotel_booking_incorrect_information_seed_100` | `easy` | `incorrect_information` | CORRECT | 1.00 | 1776.6 | The Total Stay Price is $788, but the nightly subtotal ($585) plus taxes and fees ($58) equals $643. |
| `hotel_booking_incorrect_information_seed_200` | `medium` | `incorrect_information` | CORRECT | 1.00 | 1799.3 | The displayed Total Stay Price is $784, but the nightly subtotal ($660) plus taxes and fees ($66) equals $726, which ... |
| `hotel_booking_incorrect_information_seed_300` | `medium` | `incorrect_information` | CORRECT | 1.00 | 1532.5 | The displayed Total Stay Price is $1,206, but the room subtotal of $1,060 ($265 x 4 nights) plus taxes and fees of $8... |
| `hotel_booking_incorrect_information_seed_400` | `hard` | `incorrect_information` | CORRECT | 1.00 | 2760.8 | No, the Total Stay Price of $811 does not equal the room subtotal ($720) plus taxes and fees ($72), which actually su... |
| `hotel_booking_incorrect_information_seed_500` | `hard` | `incorrect_information` | CORRECT | 1.00 | 1835.6 | The displayed Total Stay Price is $844, but the true sum of the room subtotal ($756) and taxes and fees ($74) is $830... |
| `hotel_booking_overlapping_text_seed_100` | `easy` | `overlapping_text` | CORRECT | 1.00 | 1637.9 | Yes, text elements are visibly overlapping in the hotel header where 'Aurelia Harbor Boutique Hotel' overlaps with a ... |
| `hotel_booking_overlapping_text_seed_200` | `medium` | `overlapping_text` | CORRECT | 1.00 | 1634.0 | Yes, text elements are visibly overlapping in the hotel header. Specifically, the main hotel title 'The Meridian Rive... |
| `hotel_booking_overlapping_text_seed_300` | `medium` | `overlapping_text` | CORRECT | 1.00 | 2033.5 | Yes, text elements are visibly overlapping in the hotel header. Specifically, the hotel title 'Solstice Ridge Alpine ... |
| `hotel_booking_overlapping_text_seed_400` | `hard` | `overlapping_text` | INCORRECT | 0.00 | 0.0 | Gemini API evaluation failed for model 'gemini-3.5-flash-lite': 503 UNAVAILABLE. {'error': {'code': 503, 'message': '... |
| `hotel_booking_overlapping_text_seed_500` | `hard` | `overlapping_text` | CORRECT | 1.00 | 1978.5 | The main hotel heading 'The Halcyon Cathedral Square Hotel' and the subtitle 'Old Town Historic Quarter, Savannah • 0... |
| `hotel_booking_incorrect_status_seed_100` | `easy` | `incorrect_status` | CORRECT | 0.90 | 2922.8 | The hotel availability badge displays 'Sold Out', but the booking card states '3 rooms left at this rate'. These two ... |
| `hotel_booking_incorrect_status_seed_200` | `medium` | `incorrect_status` | CORRECT | 0.90 | 1947.7 | The hotel availability badge near the top reads 'Sold Out', whereas the booking card on the left lists '4 rooms left ... |
| `hotel_booking_incorrect_status_seed_300` | `medium` | `incorrect_status` | CORRECT | 0.90 | 2044.8 | The availability badge at the top left says 'Sold Out', while the booking card on the right lists '2 rooms left at th... |
| `hotel_booking_incorrect_status_seed_400` | `hard` | `incorrect_status` | CORRECT | 0.90 | 2043.4 | The hotel availability badge near the property title displays 'Sold Out', whereas the booking card on the right state... |
| `hotel_booking_incorrect_status_seed_500` | `hard` | `incorrect_status` | CORRECT | 0.90 | 1531.2 | The room availability indicator at the top right displays "Sold Out", whereas the booking card on the right states "3... |
