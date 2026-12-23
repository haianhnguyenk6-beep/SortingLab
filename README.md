# SortingLab

Ứng dụng so sánh 6 thuật toán sắp xếp, chạy thí nghiệm, đọc CSV và xuất kết quả cho Power BI.

## [⬇ Tải SortingLab cho Windows 64-bit (ZIP)](https://github.com/haianhnguyenk6-beep/SortingLab/releases/latest/download/SortingLab_Win64.zip)

Chọn **Extract All** để giải nén toàn bộ, mở thư mục `SortingLab` rồi nhấp đúp **`START.bat`**. Giữ cửa sổ này mở trong khi dùng.

Bản Win64 có sẵn Python, NumPy, Matplotlib và ba bộ dữ liệu Superstore, Olist, Credit Card. Bạn có thể chạy benchmark ngoại tuyến. Để mở báo cáo tự làm mới, cài thêm [Power BI Desktop](https://www.microsoft.com/download/details.aspx?id=58494) hỗ trợ PBIP.

[Xem chi tiết bản phát hành và mã SHA-256](https://github.com/haianhnguyenk6-beep/SortingLab/releases/latest)

## Chạy từ mã nguồn

Dùng Python 3.12 để khớp môi trường kiểm thử. Trong thư mục dự án:

- Windows: mở `START.bat`, hoặc chạy `python start.py`.
- Linux/macOS: chạy `sh START.sh`.

Launcher cài NumPy và Matplotlib nếu thiếu, rồi mở dashboard cục bộ. Giữ cửa sổ launcher mở trong khi sử dụng.

## Lấy đủ dữ liệu Kaggle

Ba CSV trong `data/kaggle/` được quản lý bằng **Git LFS**. Tệp chỉ khoảng 130 byte là con trỏ LFS, chưa chứa dữ liệu gốc. Sau khi cài Git LFS, chạy trong repository:

```bash
git lfs install
git lfs pull
```

| Dataset | Đường dẫn | Cột mặc định |
| --- | --- | --- |
| Superstore | `data/kaggle/superstore/SampleSuperstore.csv` | `Sales` |
| Olist | `data/kaggle/olist/olist_order_items_dataset.csv` | `price` |
| Credit Card | `data/kaggle/creditcard/creditcard.csv` | `Amount` |

Nếu không lấy được dữ liệu LFS, tải CSV gốc từ trang Kaggle được liên kết trong **Real-life Data**, đặt vào đường dẫn tương ứng, hoặc tải CSV riêng lên giao diện.

## Chạy và xuất kết quả

1. **Experiment Data**: xem số liệu/biểu đồ đã lưu hoặc chạy thử dữ liệu mới.
2. **Real-life Data**: chọn CSV, cột số và kích thước mẫu, rồi chạy benchmark.
3. **Benchmark All**: chạy các dataset hợp lệ; báo rõ và bỏ qua dataset thiếu hoặc lỗi.
4. **Kết quả benchmark**: xem kết quả, tải Excel/CSV. **Công cụ nâng cao** có báo cáo chất lượng dữ liệu.

CSV cần tiêu đề, phân cách bằng dấu phẩy và mã hóa UTF-8. Giá trị trống/không hữu hạn bị bỏ qua. Cột số vẫn được nhận diện sau các dòng trống đầu tiên.

Ở mẫu trên 4.000 phần tử, các trường hợp có nguy cơ chi phí bậc hai được ghi `skipped`. Mỗi thuật toán CSV được chạy trong tiến trình riêng, giới hạn 15 giây cho kiểm tra đầu ra, đo thời gian và bộ nhớ. Quá hạn được ghi `timeout`, sau đó tiếp tục thuật toán khác. Lý do được giữ trong CSV xuất ra.

## Power BI tự động trên Windows

### Benchmark đơn

Cài Power BI Desktop hỗ trợ PBIP, mở START.bat và dùng Edge hoặc Chrome.
Trong **Experiment Data**, chọn cấu hình và nhấn **Chạy 6 thuật toán**.
Trong **Real-life Data**, chọn CSV, cột số, số phần tử và nhấn **Chạy benchmark**.
Cả hai thao tác đều ghi đè kết quả đơn mới nhất vào
`results/powerbi/single_benchmark.csv`, sau đó yêu cầu Desktop mở hoặc làm mới
cùng một dự án PBIP. Chờ làm mới xong trước khi chạy tiếp.

Trang **Benchmark đơn** so sánh thời gian trung vị (ms) và bộ nhớ đỉnh (KiB).
Các thẻ dùng DAX để chọn thuật toán nhanh nhất và ít bộ nhớ nhất trong các phép đo
thành công có số liệu. Trang thứ hai có bảng chi tiết.
Chọn **Home → Transform data → SortingBenchmark** để xem các bước Power Query
đọc CSV UTF-8, chuyển ô số trống thành null và đặt kiểu số theo en-US.
Khi cần làm mới thủ công, chọn **Home → Refresh** trong dự án vừa tạo.

### Benchmark All

Cài Power BI Desktop có hỗ trợ dự án PBIP. Mở START.bat rồi chọn Benchmark All
trong Edge hoặc Chrome. Nhấn **Chạy benchmark tổng hợp**.
Khi ghi xong CSV, SortingLab tạo một bản dự án hai trang trong
`%LOCALAPPDATA%\SortingLab\SortingLab_<mã>` và liên kết trực tiếp tới
`results/powerbi/all_datasets_benchmark.csv` của thư mục hiện tại.
Chuyển thư mục rồi chạy lại sẽ tạo dự án tương ứng. File PBIX gốc vẫn giữ dữ liệu mẫu.

Hãy để tab Home và thanh công cụ Power BI hiển thị. SortingLab tìm cửa sổ đúng mã
và tìm nút làm mới trong tối đa 110 giây. Khi báo cáo chưa có dữ liệu,
ứng dụng ưu tiên Refresh now. Với báo cáo đang mở, ứng dụng tìm nút Refresh
trong nhóm Queries. Hãy chờ báo cáo cập nhật trước khi chạy lượt kế tiếp.
Nếu dự án thiếu tệp hoặc có tệp rỗng, SortingLab khôi phục các tệp đó
từ mẫu và giữ các tệp có nội dung.
Lần đầu, Windows có thể yêu cầu chọn ứng dụng mở PBIP hoặc Power BI yêu cầu
xác nhận nguồn CSV. Hãy kiểm tra đường dẫn trước khi xác nhận.
Nếu báo cáo không tự mở, mở tệp PBIP ghi trên trang kết quả. Nếu số liệu chưa đổi,
chọn Home → Refresh. Không cần sửa đường dẫn. Xem refresh.log cạnh PBIP khi cần.
Đối chiếu Total Records với số dòng trên trang kết quả sau khi xóa bộ lọc.
Thao tác tự động phụ thuộc phiên bản, ngôn ngữ giao diện và quyền chạy PowerShell.
Sau khi ghi xong CSV, ứng dụng tự gửi yêu cầu mở hoặc làm mới Power BI Desktop.

## Power BI

Xem [hướng dẫn Power BI](powerbi/PowerBI_Dashboard_Instructions.md). Luồng web ghi:

- Lần chạy riêng mới nhất: `results/powerbi/final_benchmark.csv`.
- Benchmark All: `results/powerbi/all_datasets_benchmark.csv`.
- Lịch sử: `results/powerbi/history.csv`.

Dashboard Power BI có sẵn ở [powerbi/SortingLab_Dashboard_Final.pbix](powerbi/SortingLab_Dashboard_Final.pbix), kèm [dự án nguồn và ảnh minh họa](powerbi/README_SortingLab_Dashboard.md). Mở tệp bằng Power BI Desktop.

Dashboard này nhúng kết quả của lần đo đã lưu. Khi chạy benchmark mới, CSV mới không tự thay số liệu trong PBIX. Xem [cách cập nhật nguồn dữ liệu](powerbi/PowerBI_Dashboard_Instructions.md#cập-nhật-dashboard-có-sẵn-bằng-kết-quả-mới).

Để tạo lại báo cáo HTML sau khi đã chạy một CSV trong Real-life Data:

```bash
python -m scripts.build_dashboard
```

Lệnh mặc định đọc `results/powerbi/final_benchmark.csv`. Với tệp kết quả khác, truyền `--csv đường_dẫn_tệp.csv`. Bản HTML preview ở `powerbi/SortingLab_Interactive_Dashboard.html` cũng có thể mở riêng và nạp CSV kết quả; CSV sai định dạng được báo ngay trong trang.

## Kiểm tra mã nguồn

```bash
python -m pip install -r requirements.txt
python -m flake8 sortinglab tests
python -m pytest --cov --cov-report=term-missing
```

GitHub Actions chạy bộ kiểm thử trên Linux và kiểm tra riêng launcher trên Windows. Thời gian đo phụ thuộc máy và điều kiện chạy.
