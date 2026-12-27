[English](README.md)　·　**Tiếng Việt**　│　[Hướng dẫn dự án](docs/PROJECT.vi.md)　·　[Nguồn dữ liệu](data/sources.csv)　·　[Yêu cầu mẫu](examples/estimate.json)

# RenoSense

**Dự toán chi phí cải tạo nhà tại Hà Nội và TP.HCM**  
Python 3.12　/　FastAPI　/　scikit-learn　/　đồng mỗi m²

Đục gạch nền, trát lại tường và làm trần thả hết bao nhiêu tiền? Chỉ cần gửi tên thị trường và diện tích cần thi công của từng hạng mục. RenoSense trả về bảng dự toán chi tiết, kết quả của hai phương pháp tính và đường dẫn đến bảng giá gốc. Bạn có thể cộng thêm phí thiết kế kiến trúc hoặc nội thất.

![Minh họa lần lượt diện tích nền, tường và trần cần thi công trong căn hộ 60 m²](docs/budget-vi.gif)

## Ví dụ căn hộ 60 m² tại TP.HCM

[Ví dụ này](examples/estimate.json) dùng một căn hộ giả định và đơn giá công khai. Dự toán chỉ gồm ba hạng mục. Chi phí đục gạch cũ chưa bao gồm lát nền mới.

| Hạng mục | Diện tích | Đơn giá trung vị tại TP.HCM, đồng/m² | Thành tiền, đồng |
|:--|--:|--:|--:|
| Đục gạch nền | 60 m² | 40.000 | 2.400.000 |
| Trát tường trong nhà | 90 m² | 100.000 | 9.000.000 |
| Thi công trần thả | 45 m² | 145.000 | 6.525.000 |
| **Tổng chi phí thi công** | | | **17.925.000** |

Nếu chọn [phí thiết kế nội thất chung cư của Mộc Việt](https://mocviet.com.vn/dich-vu-thiet-ke-kien-truc-va-noi-that/), khoản cộng thêm là 10.800.000–18.000.000 đồng. Tổng dự toán đạt **28.725.000–35.925.000 đồng**. Trong khoảng này, chỉ có phí thiết kế thay đổi.

> [!IMPORTANT]
> Dữ liệu lấy từ bảng giá công khai. Chi phí quyết toán có thể khác. Hãy xác nhận vật tư, vận chuyển phế thải, hiện trạng công trình, thuế và mức phí tối thiểu với đơn vị cung cấp.

## Chạy API trên máy

Dùng Python 3.12 và Git. Kho mã đã có hệ số mô hình, nên có thể chạy ngay mà không cần huấn luyện lại.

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

Mở cửa sổ dòng lệnh thứ hai trong thư mục `RenoSense`. Trên macOS hoặc Linux, dùng `curl` thay cho `curl.exe`.

```powershell
curl.exe http://127.0.0.1:8000/health
curl.exe -H "Content-Type: application/json" --data-binary "@examples/estimate.json" http://127.0.0.1:8000/estimate
```

Đổi `market` thành `HN` trong [tệp mẫu](examples/estimate.json) để so sánh cùng khối lượng tại Hà Nội. Đổi `method` thành `ridge` để chọn kết quả học máy. Bỏ `design` nếu chỉ cần tính thi công.

| HTTP | Kết quả |
|:--|:--|
| `GET /health` | Trạng thái và số dòng dữ liệu |
| `GET /catalog?market=HCM` | Tên hạng mục song ngữ, đơn giá và nguồn cho `HCM` hoặc `HN` |
| `GET /design` | Các gói thiết kế kiến trúc và nội thất |
| `GET /sources` | Đường dẫn và ngày tra cứu |
| `POST /estimate` | Thành tiền từng dòng và tổng dự toán |
| `GET /openapi.json` | Đặc tả API ở dạng JSON |

## Nguồn số liệu

| [24 website](data/sources.csv) | [143 đơn giá thi công](data/rates.csv) | [30 mức phí thiết kế](data/design.csv) |
|:--|:--|:--|
| 18 website thi công và 6 website thiết kế | 11 hạng mục tại 2 thành phố | Chọn theo đơn vị, dịch vụ và loại thiết kế |

![Kiến trúc API gồm luồng tính chi phí thi công và luồng tra cứu phí thiết kế riêng](docs/flow-vi.gif)

Mô hình dự đoán điểm giữa của khoảng đơn giá được công bố. API nhân từng đơn giá với diện tích cần thi công. Phí thiết kế lấy từ một bảng giá do người dùng chọn và có diện tích tính phí riêng. [Hướng dẫn dự án](docs/PROJECT.vi.md) trình bày cách tìm kiếm bằng tiếng Việt, kiểm tra dữ liệu và tính dự toán.

![So sánh đơn giá trung vị theo từng hạng mục tại Hà Nội và TP.HCM](docs/rates-vi.png)

Độ dày tường và phạm vi phá dỡ có thể khác nhau giữa các bảng giá. Chẳng hạn, trong mẫu này, tường mỏng thường dày 110 mm tại Hà Nội và 100 mm tại TP.HCM. Nên đọc ghi chú quy cách trước khi so sánh.

## Học máy có giúp dự toán chính xác hơn?

Mỗi lượt đánh giá đều giữ lại toàn bộ dữ liệu của một website để kiểm thử. Hồi quy Ridge có sai số thấp hơn một chút tại TP.HCM. Trên toàn mẫu, **trung vị theo thành phố và hạng mục** có sai số tuyệt đối trung bình thấp nhất, ở mức **19.892 đồng/m²**. API mặc định chọn trung vị và luôn trả về cả hai kết quả.

![Sai số tuyệt đối trung bình của trung vị từng thành phố, hồi quy Ridge và trung vị gộp](docs/error-vi.png)

[Báo cáo đánh giá](reports/evaluation.json) đo sai số so với đơn giá công khai. Mẫu chưa có hóa đơn quyết toán công trình. Dự án chỉ gồm backend trả về JSON, không có giao diện và không cần khóa API bên ngoài.

## Huấn luyện lại và kiểm thử

Chạy trong thư mục gốc. Trên macOS hoặc Linux, thay `.\.venv\Scripts\python.exe` bằng `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe catalog.py
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Lệnh huấn luyện ghi lại [hệ số](models/ridge.json) và [báo cáo](reports/evaluation.json). Khởi động lại API để nạp thay đổi.

---

[Đọc hướng dẫn kỹ thuật](docs/PROJECT.vi.md)　·　[English version](README.md)
