# Đối chiếu workbook kết quả notebook

**Quyết định cập nhật:** Theo chỉ dẫn và ảnh người dùng cung cấp, sheet
`So_sanh_W3M` là nguồn có thẩm quyền cho bảng so sánh chính. Các giá trị trung
bình trong bảng đó được tính từ ba mốc giờ: HAZE 8.317 và XGBoost 8.412. Sự
khác biệt nhãn với các sheet chi tiết vẫn tồn tại; vì thế các kết quả bổ sung
từ những sheet đó được ghi nguồn riêng, không suy diễn là cùng một bộ dự báo.

Nguồn: `ket_qua_notebook.xlsx`, được đọc theo giá trị đã lưu. Các sheet không
có công thức hoặc chú thích mô tả cách giải quyết khác biệt. Notebook nguồn
`IntroDS_final_pipeline.ipynb` hiện có các cell tương ứng nhưng không chứa output
đã chạy, nên không thể dùng output của notebook trong workspace để phân xử.

## Mâu thuẫn cần xác nhận

| Nội dung | `So_sanh_W3M` | Bảng chi tiết | Đối chiếu khác |
| --- | --- | --- | --- |
| HAZE/Ensemble test MAE 1h/2h/3h | 5.598 / 9.051 / 10.302 (`D2:D4`) | 5.598 / 9.270 / 10.353 (`01_cell12!H2:J2`) | Mean 8.407 tại `01_cell12!K2`, `03_cell13!B2` và `09_cell21!M5` khớp hàng Ensemble trong bảng chi tiết sau làm tròn. |
| HAZE/Ensemble test Macro-F1 1h/2h/3h | 0.958 / 0.854 / 0.818 (`D14:D16`) | 0.951 / 0.852 / 0.811 (`02_cell12!H2:J2`) | Mean 0.871 tại `02_cell12!K2`, `04_cell13!B2` và `09_cell21!N5` khớp hàng Ensemble chi tiết. |
| XGBoost test MAE 1h/2h/3h | 5.612 / 9.270 / 10.353 (`D5:D7`) | 5.612 / 9.051 / 10.302 (`01_cell12!H5:J5`) | Mean 8.322 tại `01_cell12!K5`, `03_cell13!E2` và `09_cell21!M2` khớp bảng chi tiết. |
| XGBoost test Macro-F1 1h/2h/3h | 0.951 / 0.852 / 0.811 (`D17:D19`) | 0.958 / 0.854 / 0.818 (`02_cell12!H5:J5`) | Mean 0.877 tại `02_cell12!K5`, `04_cell13!E2` và `09_cell21!N2` khớp bảng chi tiết. |

Số ở cột E của `So_sanh_W3M` (`E14:E16`) chưa có tiêu đề. Không coi cột này là
một phiên bản kết quả khác nếu không có giải thích từ nhóm.

## Phạm vi dữ liệu workbook

- `01_cell12` và `02_cell12` chỉ liệt kê W3M cho bốn model, không có bảng kết
  quả đầy đủ của tám calendar còn lại.
- `03_cell13` và `04_cell13` có W3M mean so sánh với pipeline cũ, gồm ARIMA và
  SARIMA; ghi rõ baseline cũ sử dụng kết quả đã lưu, không retrain trong cell.
  Workbook không cung cấp kết quả từng horizon của hai baseline này.
- `05_cell15` có skill, khoảng bootstrap, coverage và alert metrics theo model;
  `06`–`09` có benchmark; `10` có độ bền với outage và daily refit.
- Workbook không chứa dự báo từng case, confusion matrix, điểm per-station,
  số mẫu theo từng horizon hoặc toàn bộ kết quả ablation. Không thể dựng lại
  chính xác các giá trị/biểu đồ đó chỉ từ workbook.

Các giá trị trong report cũ hoặc các file kết quả historical không được tự động
coi là kết quả mới khi không có dữ liệu nối xác nhận cùng một lần chạy.
