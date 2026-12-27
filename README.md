**English**　·　[Tiếng Việt](README.vi.md)　│　[Project guide](docs/PROJECT.md)　·　[Data sources](data/sources.csv)　·　[Sample request](examples/estimate.json)

# RenoSense

**Renovation estimates for Hà Nội and Ho Chi Minh City**  
Python 3.12　/　FastAPI　/　scikit-learn　/　VND per m²

How much would it cost to strip a tiled floor, replaster the walls and add a suspended ceiling? Send the city and measured area of each task. RenoSense returns an itemized budget, a comparison between two pricing methods and links to the original price lists. You can add a separate architecture or interior design fee.

![Animated section of a 60 m² apartment showing the floor, walls and ceiling as separate tasks](docs/budget-en.gif)

## A 60 m² apartment in Ho Chi Minh City

The [example](examples/estimate.json) uses a fictional apartment and published unit prices. Only three tasks are included. Removing the old tiles leaves the cost of the replacement floor open.

| Work | Area | Local median, VND/m² | Amount, VND |
|:--|--:|--:|--:|
| Remove floor tiles | 60 m² | 40,000 | 2,400,000 |
| Plaster interior walls | 90 m² | 100,000 | 9,000,000 |
| Install suspended ceiling | 45 m² | 145,000 | 6,525,000 |
| **Work subtotal** | | | **17,925,000** |

Choosing [Mộc Việt’s apartment interior design fee](https://mocviet.com.vn/dich-vu-thiet-ke-kien-truc-va-noi-that/) adds 10,800,000–18,000,000 VND. The resulting budget is **28,725,000–35,925,000 VND**. Only the design fee varies in this range.

> [!IMPORTANT]
> The sample captures advertised prices. Final invoices can differ. Confirm materials, disposal, site conditions, taxes and minimum charges with the provider.

## Run the API locally

Use Python 3.12 and Git. The trained coefficients ship with the repository, so you can serve estimates immediately.

```sh
git clone https://github.com/Marsbansiti/RenoSense.git
cd RenoSense
```

**Windows · PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

<details>
<summary><b>macOS / Linux</b></summary>

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

</details>

<details>
<summary><b>Docker</b></summary>

```sh
docker build -t renosense .
docker run --rm -p 127.0.0.1:8000:8000 renosense
```

</details>

Open a second terminal in `RenoSense`. On macOS or Linux, use `curl` in place of `curl.exe`.

```powershell
curl.exe http://127.0.0.1:8000/health
curl.exe -H "Content-Type: application/json" --data-binary "@examples/estimate.json" http://127.0.0.1:8000/estimate
```

Change `market` to `HN` in the [sample](examples/estimate.json) to compare the same quantities in Hanoi. Set `method` to `ridge` to select the ML prediction. Omit `design` to price only the work.

| HTTP | Response |
|:--|:--|
| `GET /health` | Status and data counts |
| `GET /catalog?market=HCM` | Bilingual task names, prices and sources for `HCM` or `HN` |
| `GET /design` | Architecture and interior fee options |
| `GET /sources` | Original URLs and review dates |
| `POST /estimate` | Line items and budget totals |
| `GET /openapi.json` | Machine-readable API schema |

## Where the figures come from

| [24 websites](data/sources.csv) | [143 construction rates](data/rates.csv) | [30 design fees](data/design.csv) |
|:--|:--|:--|
| 18 contractors and 6 design providers | 11 tasks in 2 cities | Selected by provider, service and variant |

![Animated API architecture showing the construction model and independent design lookup](docs/flow-en.gif)

The construction model learns the midpoint of each advertised price range. The API multiplies unit prices by task areas. A design fee comes from one chosen price list and uses its own area. The [project guide](docs/PROJECT.md) explains the Vietnamese search queries, data checks and calculations.

![Comparison of advertised median unit prices by task in Hanoi and Ho Chi Minh City](docs/rates-en.png)

Wall thickness and demolition scope differ across listings. For example, a thin wall typically means 110 mm in the Hanoi sample and 100 mm in the Ho Chi Minh City sample. Read the scope notes before comparing prices.

## Did machine learning improve the estimate?

Each evaluation round held out an entire contractor website. Ridge regression performed slightly better in Ho Chi Minh City, but the **local median** had the lowest overall mean absolute error at **19,892 VND/m²**. That makes it the default. Both predictions are included in every estimate.

![Mean absolute error on unseen websites for local median, Ridge and pooled median](docs/error-en.png)

The [evaluation](reports/evaluation.json) measures prediction error against published unit rates. There are no completed-project invoices in the sample. The service runs as a JSON backend with no frontend or external API keys.

## Retrain and test

Run from the repository root. On macOS or Linux, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe catalog.py
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Training rewrites the [coefficients](models/ridge.json) and [evaluation report](reports/evaluation.json). Restart the API to pick up changes.

---

[Read the technical guide](docs/PROJECT.md)　·　[Xem bản tiếng Việt](README.vi.md)
