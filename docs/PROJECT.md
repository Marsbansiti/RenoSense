[RenoSense](../README.md)　/　Field guide　·　[Tiếng Việt](PROJECT.vi.md)

# From a price list to a renovation budget

A homeowner wants to strip the existing floor, plaster the inside walls and install a suspended ceiling. The apartment measures 60 m². The plasterer will cover 90 m² and the ceiling installer only 45 m². Multiplying every price by 60 would hide both differences.

RenoSense estimates the price of **one square metre of a specific task**. The caller supplies the measured quantities. Design work follows a separate path because the services and deliverables differ by studio.

![The API combines a model or median for construction with a separately selected design tariff](flow-en.gif)

## 01　Build a traceable sample

The [source register](../data/sources.csv) records the page URL, website, market and review date. Eleven construction sites cover Ho Chi Minh City (`VN01–11`) and seven cover Hanoi (`VN12–18`). Six more publish design fees (`VN19–24`). The review date, 27 December 2026, says when the page was checked. Some prices may be older.

These Vietnamese searches illustrate how to find tables and exclude domains already reviewed.

```text
"báo giá sửa chữa nhà" "đục" "trần thạch cao" "sơn" m2 TP HCM tháo dỡ gạch
"báo giá cải tạo" "tháo dỡ" "lát nền" "sơn" m2 Hà Nội sửa nhà trọn gói
"Phá dỡ tường 110" "tháo dỡ trần thạch cao" "xây tường" báo giá sửa chữa nhà hà nội m2 -site:hunganhgroups.vn -site:xaydunghaiphat.com
site:vn "thiết kế nội thất chung cư" "thiết kế kiến trúc" nhà phố đơn giá m2 TP HCM bảng giá hiện đại
```

1. Read the column headings, unit, service area and scope. Use the advertised market or provider location as a city proxy. Omit ambiguous figures and items sold by volume, length or lump sum.
2. Retain one comparable row per domain and task in [rates.csv](../data/rates.csv). Keep fixed prices as equal endpoints. Record the published interval for ranges. Preserve differences in `scope_note` where available.
3. Use `listed` for a direct price, `sum` for the sum of labour and material endpoints, and `total` for a printed total with checkable components. [catalog.py](../catalog.py) verifies component arithmetic, positive ordered endpoints, unique source keys and at least three publishers per city and task.
4. Keep [design.csv](../data/design.csv) separate. The caller picks one exact combination of source, service and variant. Confirm minimum fees, drawing packages and area rules on the linked page.

**Audit one row.** [Việt Quang, VN02](https://kientrucvietquang.net/sua-nha-tron-goi-tp-hcm/) lists 140,000 VND for materials and 50,000–57,000 VND for labour per m² of 100 mm wall. Adding the endpoints gives 190,000–197,000. The training target is the midpoint of 193,500 VND/m².

## 02　Choose the right surface

Each city column counts distinct websites contributing that task. Use `GET /catalog?market=HCM` or `GET /catalog?market=HN` to see unit rates and source IDs.

| Item code | Task | Hà Nội | TP.HCM |
|:--|:--|--:|--:|
| `floor_tile_removal` | Remove floor tiles | 4 | 11 |
| `wall_tile_removal` | Remove wall tiles | 3 | 8 |
| `ceiling_removal` | Remove gypsum ceiling | 7 | 7 |
| `thin_wall_removal` | Remove thin brick wall | 7 | 8 |
| `thick_wall_removal` | Remove thick brick wall | 6 | 7 |
| `thin_wall_build` | Build thin brick wall | 7 | 9 |
| `thick_wall_build` | Build thick brick wall | 6 | 7 |
| `interior_plaster` | Plaster interior wall | 7 | 7 |
| `exterior_plaster` | Plaster exterior wall | 4 | 6 |
| `drop_ceiling` | Install suspended ceiling | 5 | 7 |
| `gypsum_partition` | Install two-sided gypsum partition | 5 | 5 |

Thin and thick walls generally mean 100 and 200 mm in HCM, 110 and 220 mm in HN. Some demolition entries include frames or debris handling. The price differences can reflect scope as well as location. Neither city sample represents the whole market.

## 03　Test the estimate against an unseen website

[train.py](../train.py) fits Ridge regression with a penalty of 0.12. It encodes city, task and their interaction as indicator variables and predicts the natural log of the midpoint. Exponentiating gives a positive rate. Area scales the result after prediction, so doubling an area doubles its cost before rounding. The model cannot learn a volume discount.

For each of 18 folds, remove all rows from one website, fit on the other 17 and score the omitted rows. Compute each baseline on those same training rows. Every one of the 143 observations appears once in the [evaluation report](../reports/evaluation.json). The field `national_task_median` pools the two sampled cities by task.

| Method | MAE, VND/m² | Median absolute % error | WAPE |
|:--|--:|--:|--:|
| Median within city and task | **19,892** | **10.13%** | **11.89%** |
| Ridge | 21,848 | 10.34% | 13.06% |
| Pooled task median | 62,740 | 26.45% | 37.49% |

MAE averages the absolute difference in unit prices. The middle column gives the median of each row’s absolute error divided by its target. WAPE divides the sum of absolute errors by the sum of targets.

Ridge had lower MAE in HCM (13,974 versus 14,433), but higher MAE in HN (32,432 versus 27,230). The API defaults to the local median on overall MAE and returns both estimates. After evaluation the training script fits all rows and writes [JSON coefficients](../models/ridge.json). [pricing.py](../pricing.py) uses those weights directly at inference.

## 04　Read the response

Send the [example request](../examples/estimate.json) to `POST /estimate`. Use 1–11 distinct `work` items. Each `area_m2` must be a JSON number greater than zero and at most 10,000. Combine duplicate areas before sending. Unknown fields, invalid categories, repeated items and unmatched design selections return HTTP 422.

| Response field | Interpretation |
|:--|:--|
| `items` | Per-task prices, source IDs, measured areas and extended line totals. Unit prices and then line totals round half up to whole đồng. |
| `work_totals_vnd` | Sums for both methods and the sums of the lowest and highest advertised endpoints across tasks. |
| `selected_work_vnd` | Work subtotal for `method`, either `local_median` or `ridge`. |
| `design` | One optional fee from `GET /design`. Supply `source_id`, `service`, `variant` and its own `area_m2`. Omit the object for work only. |
| `selected_plus_design_vnd` | Selected work subtotal plus each design endpoint. Without a fee, both ends equal the work subtotal. |
| `sources` | Maps the contributing IDs to their original pages. |

In the example, work costs 17,925,000 VND by local median or 18,131,100 by Ridge. The observed work endpoints total 15,000,000 and 27,450,000 VND. They may combine different vendors and **do not describe a confidence interval**.

[VN24, Mộc Việt](https://mocviet.com.vn/dich-vu-thiet-ke-kien-truc-va-noi-that/) lists apartment interior design at 180,000–300,000 VND/m². For 60 m² the fee adds 10.8–18 million VND to the selected subtotal. No furniture or installation is inferred from that fee.

## 05　Before using a budget

The example excludes new floor tiles, plumbing, wiring and every other unrequested task. Check site access, material quality, transport, disposal, minimum charges and VAT with the contractor. Websites can reuse price tables. Holding out a domain cannot eliminate that overlap. The sample contains no invoices or synthetic training rows.

To refresh the catalogue, update the register and CSV rows together, run `python catalog.py`, retrain, rerun the tests and review the report. Restart the API to reload its files. Refresh the static illustrations if figures change. For real-world validation, collect dated, itemized completed jobs with consent and evaluate on a later time period before claiming invoice accuracy.
