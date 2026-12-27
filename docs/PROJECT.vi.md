[RenoSense](../README.vi.md)　/　Hướng dẫn dự án　·　[English](PROJECT.md)

# Từ bảng đơn giá đến dự toán cải tạo nhà

Một chủ nhà muốn đục gạch nền, trát lại tường trong nhà và làm trần thả. Căn hộ rộng 60 m², nhưng diện tích tường cần trát là 90 m² và chỉ có 45 m² trần cần thi công. Nếu nhân tất cả đơn giá với 60, dự toán sẽ thiếu tiền trát tường và thừa tiền làm trần.

RenoSense ước tính **đơn giá cho mỗi mét vuông của từng hạng mục**. Người dùng nhập diện tích thực tế cần thi công. Phí thiết kế được tính riêng vì mỗi đơn vị cung cấp một gói dịch vụ khác nhau.

![Hai luồng tính chi phí thi công và tra phí thiết kế cùng trả kết quả dưới dạng JSON](flow-vi.gif)

## 01　Thu thập và đối chiếu đơn giá

[Danh mục nguồn](../data/sources.csv) ghi đường dẫn, tên miền, thị trường và ngày kiểm tra. Mẫu gồm 11 website thi công tại TP.HCM (`VN01–11`), 7 tại Hà Nội (`VN12–18`) và 6 website công bố phí thiết kế (`VN19–24`). Ngày 27/12/2026 là ngày tra cứu. Một số bảng giá có thể đã được đăng từ trước.

Có thể dùng các truy vấn sau để tìm bảng giá bằng tiếng Việt và loại những tên miền đã xem.

```text
"báo giá sửa chữa nhà" "đục" "trần thạch cao" "sơn" m2 TP HCM tháo dỡ gạch
"báo giá cải tạo" "tháo dỡ" "lát nền" "sơn" m2 Hà Nội sửa nhà trọn gói
"Phá dỡ tường 110" "tháo dỡ trần thạch cao" "xây tường" báo giá sửa chữa nhà hà nội m2 -site:hunganhgroups.vn -site:xaydunghaiphat.com
site:vn "thiết kế nội thất chung cư" "thiết kế kiến trúc" nhà phố đơn giá m2 TP HCM bảng giá hiện đại
```

1. Đọc tiêu đề cột, đơn vị tính, khu vực phục vụ và phạm vi công việc. Gán thành phố theo khu vực cung cấp dịch vụ hoặc địa chỉ đơn vị. Loại số liệu mơ hồ và giá tính theo m³, mét dài hoặc trọn gói.
2. Trong [rates.csv](../data/rates.csv), mỗi tên miền chỉ đóng góp một dòng cho mỗi hạng mục. Với đơn giá cố định, hai cận bằng nhau. Với khoảng giá, giữ nguyên hai cận. Ghi chú khác biệt về quy cách trong `scope_note` nếu có.
3. Dùng `listed` cho đơn giá niêm yết trực tiếp, `sum` khi cộng từng cận của giá vật tư và nhân công, `total` khi đối chiếu được giá tổng với các thành phần. [catalog.py](../catalog.py) kiểm tra phép cộng, thứ tự và tính dương của hai cận, nguồn trùng lặp và yêu cầu ít nhất ba nguồn cho mỗi hạng mục tại mỗi thành phố.
4. Lưu riêng [design.csv](../data/design.csv). Chọn đúng một tổ hợp gồm nguồn, dịch vụ và loại thiết kế. Kiểm tra phí tối thiểu, thành phần hồ sơ và cách tính diện tích trên trang gốc.

**Ví dụ đối chiếu.** [Việt Quang, VN02](https://kientrucvietquang.net/sua-nha-tron-goi-tp-hcm/) công bố vật tư 140.000 đồng và nhân công 50.000–57.000 đồng cho mỗi m² tường 100 mm. Tổng là 190.000–197.000 đồng/m². Mô hình dùng điểm giữa của khoảng giá là 193.500 đồng/m².

## 02　Chọn đúng diện tích thi công

Hai cột thành phố cho biết số website có đơn giá phù hợp. Gọi `GET /catalog?market=HCM` hoặc `GET /catalog?market=HN` để xem đơn giá và mã nguồn dữ liệu.

| Mã | Hạng mục | Hà Nội | TP.HCM |
|:--|:--|--:|--:|
| `floor_tile_removal` | Đục gạch nền | 4 | 11 |
| `wall_tile_removal` | Đục gạch ốp tường | 3 | 8 |
| `ceiling_removal` | Tháo trần thạch cao | 7 | 7 |
| `thin_wall_removal` | Phá tường gạch mỏng | 7 | 8 |
| `thick_wall_removal` | Phá tường gạch dày | 6 | 7 |
| `thin_wall_build` | Xây tường gạch mỏng | 7 | 9 |
| `thick_wall_build` | Xây tường gạch dày | 6 | 7 |
| `interior_plaster` | Trát tường trong nhà | 7 | 7 |
| `exterior_plaster` | Trát tường ngoài nhà | 4 | 6 |
| `drop_ceiling` | Thi công trần thả | 5 | 7 |
| `gypsum_partition` | Thi công vách thạch cao hai mặt | 5 | 5 |

Tường mỏng và tường dày thường tương ứng với 100 và 200 mm tại TP.HCM, 110 và 220 mm tại Hà Nội. Một số đơn giá phá dỡ gồm cả tháo khung cửa hoặc vận chuyển phế thải. Chênh lệch giữa hai nhóm còn phụ thuộc vào phạm vi công việc. Mẫu này chưa đại diện cho toàn thị trường.

## 03　Kiểm thử trên website chưa dùng để huấn luyện

[train.py](../train.py) huấn luyện mô hình hồi quy Ridge với hệ số phạt 0,12. Thành phố, hạng mục và cặp thành phố–hạng mục được mã hóa thành các biến chỉ báo. Mô hình dự đoán logarit tự nhiên của điểm giữa khoảng giá, sau đó lấy hàm mũ để thu được đơn giá dương. Diện tích chỉ dùng để tính thành tiền. Mô hình chưa tính chiết khấu theo khối lượng.

Trong mỗi lượt, hệ thống giữ lại toàn bộ dữ liệu của một website để kiểm thử, huấn luyện trên 17 website còn lại và tính các trung vị trên cùng tập huấn luyện. Sau 18 lượt, mỗi dòng trong 143 dòng đều được kiểm thử đúng một lần. Trường `national_task_median` trong [báo cáo](../reports/evaluation.json) là trung vị theo hạng mục gộp hai thành phố trong mẫu.

| Phương pháp | MAE, đồng/m² | Trung vị sai số phần trăm tuyệt đối | WAPE |
|:--|--:|--:|--:|
| Trung vị theo thành phố và hạng mục | **19.892** | **10,13%** | **11,89%** |
| Hồi quy Ridge | 21.848 | 10,34% | 13,06% |
| Trung vị gộp theo hạng mục | 62.740 | 26,45% | 37,49% |

MAE là trung bình độ lệch tuyệt đối giữa đơn giá dự đoán và đơn giá tham chiếu. Cột kế tiếp lấy trung vị của tỷ lệ sai số tuyệt đối trên từng dòng. WAPE lấy tổng sai số tuyệt đối chia cho tổng đơn giá tham chiếu.

Tại TP.HCM, MAE của Ridge thấp hơn trung vị địa phương (13.974 so với 14.433). Tại Hà Nội, MAE của Ridge cao hơn (32.432 so với 27.230). Xét toàn mẫu, trung vị địa phương có MAE thấp nhất nên API mặc định chọn phương pháp này và vẫn trả về cả hai kết quả. Sau kiểm thử, mô hình được huấn luyện lại trên toàn bộ mẫu và lưu [hệ số dạng JSON](../models/ridge.json) cho [pricing.py](../pricing.py).

## 04　Đọc kết quả

Gửi [yêu cầu mẫu](../examples/estimate.json) đến `POST /estimate`. Danh sách `work` gồm 1–11 hạng mục khác nhau. Trường `area_m2` phải là số JSON lớn hơn 0 và không vượt quá 10.000. Cộng diện tích của cùng một hạng mục trước khi gửi. Trường thừa, mã sai, hạng mục trùng hoặc lựa chọn thiết kế không khớp đều trả về HTTP 422.

| Trường | Ý nghĩa |
|:--|:--|
| `items` | Đơn giá, mã nguồn dữ liệu, diện tích và thành tiền từng dòng. Làm tròn đơn giá rồi làm tròn thành tiền đến đồng, từ 0,5 làm tròn lên. |
| `work_totals_vnd` | Tổng theo hai phương pháp và tổng các cận thấp nhất, cao nhất của từng hạng mục. |
| `selected_work_vnd` | Tổng chi phí thi công theo `method`, chọn `local_median` hoặc `ridge`. |
| `design` | Một mức phí tùy chọn từ `GET /design`. Nhập `source_id`, `service`, `variant` và `area_m2` riêng. Bỏ trường này nếu chỉ tính thi công. |
| `selected_plus_design_vnd` | Tổng thi công đã chọn cộng từng cận phí thiết kế. Nếu bỏ phí thiết kế, hai cận đều bằng tổng thi công. |
| `sources` | Liên kết từng mã nguồn dữ liệu với trang báo giá gốc. |

Trong ví dụ, chi phí thi công là 17.925.000 đồng theo trung vị địa phương hoặc 18.131.100 đồng theo Ridge. Tổng các cận quan sát được là 15.000.000 và 27.450.000 đồng. Các cận có thể đến từ nhiều nhà thầu và **không phải khoảng tin cậy**.

[VN24, Mộc Việt](https://mocviet.com.vn/dich-vu-thiet-ke-kien-truc-va-noi-that/) công bố phí thiết kế nội thất chung cư 180.000–300.000 đồng/m². Với 60 m², phí thiết kế cộng thêm 10,8–18 triệu đồng. Khoản này chưa bao gồm mua sắm hay lắp đặt nội thất.

## 05　Trước khi sử dụng dự toán

Ví dụ chưa tính lát gạch mới, điện nước và các hạng mục ngoài danh sách. Cần xác nhận với nhà thầu về lối vận chuyển, chất lượng vật tư, xử lý phế thải, mức phí tối thiểu và VAT. Nhiều website có thể đăng lại cùng bảng giá, nên cách tách theo tên miền vẫn có thể gặp dữ liệu trùng. Mẫu huấn luyện không chứa hóa đơn quyết toán hay dữ liệu giả lập.

Khi cập nhật, sửa danh mục nguồn cùng các tệp CSV, chạy `python catalog.py`, huấn luyện lại, chạy kiểm thử và xem báo cáo. Khởi động lại API để nạp dữ liệu mới. Cập nhật hình minh họa nếu số liệu thay đổi. Muốn đánh giá độ chính xác so với chi phí thực tế, cần được phép thu thập hồ sơ quyết toán theo hạng mục, có ngày thi công và dành riêng giai đoạn sau để kiểm thử.
