# Đánh giá nghiêm ngặt báo cáo HAZE — bản làm việc

## Phạm vi và cách chấm

Đây là bản tự đánh giá theo một rubric **tự xây dựng**, mô phỏng yêu cầu
nghiêm ngặt đối với báo cáo project Introduction to Data Science. Vì chưa có
rubric chính thức, đề bài chi tiết hoặc file slide của môn học, điểm dưới đây
không dự đoán điểm của giảng viên và không xác nhận tuân thủ yêu cầu riêng của
môn. Đánh giá dựa trên `docs/main.tex`, PDF, các bảng, CSV kết quả và những
đoạn code liên quan; không phải một cuộc tái lập toàn bộ 54 cấu hình. Đây cũng
không phải phản biện độc lập vì người đánh giá đã tham gia chỉnh sửa report.

Quy ước: mỗi tiêu chí có tối đa 10 điểm. Điểm cao đòi hỏi vừa trình bày rõ vừa
có bằng chứng phù hợp; nội dung dài hoặc nhiều hình không tự động được điểm cao.

| Tiêu chí | Điểm | Lý do chính |
| --- | ---: | --- |
| 1. Bài toán và động lực | 8/10 | Bài toán, đơn vị dự báo, 1–3 giờ và ứng dụng được nêu rõ; phạm vi vận hành thực tế cần định nghĩa chặt hơn. |
| 2. Prior work và khoảng trống | 5/10 | Có nhiều hướng tiếp cận, nhưng chưa có bảng đối chiếu hệ thống; chưa xác minh độc lập toàn bộ trích dẫn và tuyên bố novelty. |
| 3. Dữ liệu và nguồn gốc | 6/10 | Có thống kê theo trạm và missingness; metadata trạm, quy trình tải và tính sẵn có tại thời điểm dự báo còn thiếu. |
| 4. EDA và feature engineering | 7/10 | EDA đa dạng và giải thích feature; một số phân tích regime khó tái lập từ mô tả, đóng góp từng nhóm feature chưa được kiểm tra. |
| 5. Methodology và định nghĩa output | 7/10 | Có pipeline, loss, công thức ensemble và lịch train; ký hiệu preprocessing chưa nhất quán theo horizon, category cần được giới hạn đúng ý nghĩa. |
| 6. Thiết kế đánh giá và tính hợp lệ | 4/10 | Có chronological split và persistence, nhưng validation tái sử dụng, test từng được xem, tập chung loại nhiều ca nồng độ cao và mẫu đánh giá nhỏ. |
| 7. Kết quả và lập luận | 6/10 | Có số liệu, đối chứng và coverage; lợi thế ensemble nhỏ, uncertainty cho so sánh thành phần và ablation còn thiếu. |
| 8. Khả năng tái lập | 4/10 | Có mã, manifest và dữ liệu; full run chưa được tái lập trong lần review này, môi trường hiện tại thiếu dependency và một số tài liệu/export cũ. |
| 9. Viết và tổ chức | 6/10 | Có cấu trúc học thuật, abstract và conclusion; phần thân dài, lặp, và diễn đạt tên phương pháp chưa nhất quán hoàn toàn. |
| 10. Hình, bảng và hình thức | 5/10 | Bảng có đơn vị, support và baseline; hình dự báo vẫn ghi W3M/Ensemble, tiêu đề/địa chỉ trạm và thông tin nhóm cần rà. |
| **Tổng** | **58/100** | Điểm nghiêm khắc cho phiên bản hiện tại, không phải điểm chính thức của môn. |

## Nhận xét tổng thể

Project có bài toán thực tế, nguồn kết quả phong phú và nỗ lực đáng ghi nhận về
chronological evaluation, persistence baseline, mô hình time series, phân tích
coverage và giới hạn. Tuy vậy, bản hiện tại phù hợp hơn với **một nghiên cứu
thăm dò có phân tích kỹ** hơn là bằng chứng chắc chắn rằng một framework mới có
thể triển khai vận hành. Vấn đề cần ưu tiên là sức mạnh của đánh giá và tính
thống nhất, không phải thêm nhiều chữ hoặc thêm nhiều biểu đồ.

## Lỗi và rủi ro ưu tiên cao

### 1. Test không phải kiểm định độc lập hoàn toàn

- **Bằng chứng:** report ghi giai đoạn test đã từng được xem trong quá trình
  phát triển (`main.tex`, phần cuối Results, khoảng dòng 1410); cùng validation
  dùng để tune XGBoost rồi chọn cấu hình (khoảng dòng 1197).
- **Hệ quả:** 7.562 MAE và 18.8% là kết quả đánh giá retrospective trên cửa sổ
  cụ thể, không đủ chứng minh hiệu quả trên dữ liệu tương lai chưa từng sử dụng.
  Không suy diễn rằng có rò rỉ trực tiếp chỉ từ việc này.
- **Cần làm:** nếu có thời gian, khóa pipeline và đánh giá trên giai đoạn mới;
  nếu chưa, giữ nhãn retrospective ở abstract/kết luận và tránh dùng ngôn ngữ
  cho thấy đây là independent test.

### 2. Kết quả headline dựa trên tập con loại nhiều ca khó

- **Bằng chứng:** `results/updated/coverage.csv`: 95/96/95 common cases so với
  111/112/111 eligible cases. Report nêu 36 trong 48 forecast bị loại khỏi
  common set có nồng độ ≥80 µg/m³; MAE 3h của HAZE tăng từ 9.065 lên 10.416
  khi xét toàn bộ case HAZE dự báo được (`main.tex`, khoảng dòng 1350–1390).
- **Hệ quả:** 18.8% và MAE 7.562 có giá trị cho tập so sánh chung, không nên
  được đọc như hiệu năng chung cho mọi giờ. Common set dựa trên tính khả dụng
  của **tất cả** 54 cấu hình nên có thể bị chi phối bởi baseline yếu/khó fit.
- **Cần làm:** trình bày common và all-available cạnh nhau ngay tại kết quả
  chính; cân nhắc thêm so sánh cặp HAZE–persistence trên tập HAZE dự báo được,
  báo số case và cách xử lý thiếu. Không thay bằng tỷ lệ chưa tính.

### 3. Bằng chứng cho mức ô nhiễm nghiêm trọng còn rất yếu

- **Bằng chứng:** `results/updated/class_support.csv`: Very bad có 0/0/1 case,
  Hazardous có 0/0/0 case trên common test. Macro-F1 lấy trung bình các class
  có thực trong từng horizon (`src/hanoi_pm25/analysis.py`, dòng 21–26).
- **Hệ quả:** điểm F1 cao không chứng minh model phát hiện tốt mọi mức nguy
  hiểm; tập class khác nhau giữa các horizon làm so sánh F1 khó hơn. Việc không
  có nhãn Hazardous trong test cũng không chứng minh nhận diện được class đó.
- **Cần làm:** giữ bảng support, nêu định nghĩa Macro-F1 ngay cạnh bảng, bổ
  sung confusion matrix/scores theo class và kiểm tra nhiều đợt ô nhiễm khác.

### 4. HAZE chưa chứng minh rõ giá trị riêng của ensemble

- **Bằng chứng:** `results/updated/best_calendar_comparison.csv`: mean test
  MAE HAZE 7.562, XGBoost 7.557 và Random Forest 7.712. Chênh lệch HAZE–XGBoost
  khoảng 0.005 µg/m³, còn validation chọn HAZE trên cùng kỳ đã dùng tuning.
- **Hệ quả:** có thể nói HAZE được chọn theo validation và tương đương gần đúng
  XGBoost trong cửa sổ này; chưa thể nói HAZE vượt XGBoost hoặc ensemble mang
  lại cải thiện ổn định. Đặt tên HAZE không tự tạo ra đóng góp thuật toán mới.
- **Cần làm:** báo chênh lệch cặp theo ngày và khoảng bất định, kiểm tra nhiều
  giai đoạn; diễn đạt đóng góp là framework/thiết kế thực nghiệm thay vì hàm ý
  có thuật toán mới nếu chưa có bằng chứng.

### 5. Ablation thay nhiều thuộc tính cùng lúc

- **Bằng chứng:** `main.tex`, Section 7 và `tables/updated_ablation.tex`: đổi
  calendar đồng thời đổi số hàng, tuổi dữ liệu, mùa và mức missingness; số hàng
  chỉ là ví dụ tại cutoff đầu tiên, horizon 1.
- **Hệ quả:** chênh lệch score cho thấy sensitivity của toàn bộ lựa chọn lịch
  sử; không chứng minh riêng tác động của recency, sample size hay mùa. W1Y test
  mean 7.488 thấp hơn W3M/HAZE 7.562; chênh lệch chưa có khoảng bất định cặp.
- **Cần làm:** giữ kết luận theo validation, thêm matched-sample hoặc
  repeated-window sensitivity nếu có thời gian; tránh diễn giải quan hệ nhân quả.

### 6. Giả định đầu vào realtime chưa được chứng minh

- **Bằng chứng:** report thừa nhận chưa tái dựng latency và weather-data
  vintages (`main.tex`, khoảng dòng 1205); features dùng weather và quan trắc
  trạm lân cận cùng thời điểm (`updated_pipeline.py`, `engineer`).
- **Hệ quả:** feature chỉ dùng timestamp hiện tại/quá khứ vẫn có thể chưa sẵn
  sàng lúc phát hành; score offline chưa đủ chứng minh khả năng vận hành.
- **Cần làm:** lập bảng feature → thời điểm phát hành/nguồn/vintage; nếu không
  có metadata, gắn nhãn retrospective và thử sensitivity với độ trễ hợp lý.

### 7. Provenance và nhận diện trạm chưa đủ mạnh

- **Bằng chứng:** `data/README.md`, `docs/main.tex` Data Overview và bảng trạm:
  snapshot có sáu ID, nhưng metadata tên/địa bàn và quy trình thu thập gốc chưa
  được xác minh đầy đủ; mỗi trạm thiếu các khoảng khác nhau.
- **Hệ quả:** không chứng minh được mỗi phường một trạm, cũng như độ đại diện
  không gian của hai trạm test. Không coi lưới gần ba năm là ba năm đo liên tục.
- **Cần làm:** cung cấp bảng mapping ID–tên–tọa độ–nguồn gốc–giai đoạn–độ phủ;
  xác minh và lưu metadata, điều khoản và cách tải gốc nếu nhóm có.

### 8. Tái lập chưa được kiểm chứng trong môi trường hiện tại

- **Bằng chứng:** chạy `python -m pytest -q` thất bại vì package chưa nằm trong
  đường import; đặt `PYTHONPATH=src` thì thu thập test vẫn lỗi do thiếu
  `seaborn` và `xgboost`. Điều này phản ánh môi trường review hiện tại, không
  chứng minh bản thân code sai. `results/updated/environment.json` ghi môi
  trường đã chạy trước; lần review này chưa cài dependency hoặc chạy lại fits.
- **Hệ quả:** không thể khẳng định kiểm thử hay tái lập độc lập đã thành công.
  `docs/README.md` cũng mô tả bố cục cũ và archive cũ còn tồn tại.
- **Cần làm:** tạo môi trường sạch theo file version, cài package, chạy test và
  lệnh analyze/refit phù hợp; ghi phiên bản, lệnh, thời gian, sai khác số và
  platform. Kiểm tra riêng runner dùng Linux `fork` khi thao tác trên Windows.

## Những vấn đề khác cần sửa trước khi nộp

9. **Ký hiệu horizon chưa thống nhất.** Problem Formulation dùng $T_d$ và
   $\mathbf z_{s,t}$ (`main.tex`, khoảng dòng 760), nhưng preprocessing được fit
   theo từng ngày **và horizon** và Methodology dùng $T_{d,h}$. Sửa ký hiệu
   xuyên suốt và giải thích mỗi horizon có thể có số cột indicator khác nhau.
10. **Tên phương pháp trong hình.** Bảng gọi HAZE, nhưng title nằm trong ảnh
    `docs/results/updated_forecasts.png` vẫn hiện `W3M/Ensemble`. Đổi title ảnh
    và script tạo ảnh, đồng thời rà abstract/conclusion/slide để thống nhất tên.
11. **Regime/state chưa đủ tái lập.** Hình `docs/results/eda/a5_regimes.png`
    có R1–R4 nhưng caption tại Appendix D chưa nêu thuật toán, cách tạo
    vector ngày, xử lý missing, số cluster, thang đo và cách đặt tên. Cần tìm
    code EDA gốc; nếu không có, ghi rõ hình mang tính minh họa và giới hạn.
12. **Ý nghĩa category cần nhất quán.** Report dùng NowCast và mapping của dự án
    dựa trên thành phần PM2.5; không suy ra đây là overall AQI nhiều chất hay
    khẳng định tuân thủ hoàn toàn quy định nếu chưa kiểm tra từng quy tắc gốc.
    Cần xác minh tiêu chuẩn/ngưỡng và nguồn, rồi nói rõ đây là category dẫn xuất.
13. **Source claims cần citation audit.** Các phát biểu y tế, bối cảnh Hà Nội và
    so sánh prior work có trích dẫn, nhưng review này chưa xác minh từng nguồn
    hỗ trợ đúng từng con số. Rà DOI, năm, tập bài, bối cảnh và câu được dẫn;
    không kết luận nguồn sai khi chưa kiểm chứng.
14. **Hình thức và phiên bản.** Rà tên thành viên, môn học, giảng viên, ngày,
    nguồn hình và định dạng theo yêu cầu môn. Bản `overleaf_export/` là bản cũ;
    giữ một bản nộp rõ ràng, kiểm tra sau xuất ZIP và thống nhất README. Không
    có file slide hoàn chỉnh trong workspace để kết luận slide đúng hay sai.
15. **Độ dài và mạch viết.** Report khoảng 57 trang gồm bìa/phụ lục; Methodology,
    Results và Ablation có chỗ nhắc lại cùng protocol hoặc số liệu. Giữ mạch
    chính, chuyển chi tiết lặp và bảng tham số dài sang appendix, đồng thời giải
    nghĩa 18 task–calendar so với 54 model–calendar để tránh người đọc hiểu nhầm.

## Thứ tự cải thiện thực tế

1. **Trước khi nộp:** thống nhất tên HAZE trên hình và chữ; sửa ký hiệu $T_{d,h}$;
   làm rõ state/regime; đưa common/all-available và giới hạn test cạnh headline;
   kiểm tra thông tin bìa, metadata trạm và file nộp. Đây chủ yếu là sửa báo cáo.
2. **Nếu có thời gian chạy thêm:** cài môi trường sạch, chạy test, tính so sánh
   cặp HAZE–persistence và HAZE–XGBoost cùng uncertainty; kiểm tra all-available,
   augmentation và feature groups theo một protocol cố định.
3. **Cho checkpoint sau:** thu thập test tương lai qua các mùa/trạm, kiểm tra
   data latency/vintage, và so sánh 30-hour lookback hoặc daily-aggregated task.

## Kiểm tra đã thực hiện và giới hạn

- Đọc cấu trúc report, phần chính và các đoạn phương pháp/kết quả; kiểm tra
  bảng chính, bảng ablation, coverage, class support, fit status và code lựa chọn
  mẫu, model, dự báo và metric. Kiểm tra ảnh forecast.
- Đối chiếu số test trong `final_metrics.csv` với bảng; các số được nêu ở trên
  khớp đến mức làm tròn. Fit log ghi 10 trường hợp Y_DAY/time-series không có
  fit hợp lệ; chưa tự chạy lại full training.
- Hai lần chạy pytest đều dừng khi thu thập test vì môi trường thiếu package
  hoặc đường import như mô tả ở mục 8. Không xem đó là test pass hay kết luận code
  sai. Chưa xác minh toàn bộ nguồn bên ngoài, formal course rubric hoặc slide.
