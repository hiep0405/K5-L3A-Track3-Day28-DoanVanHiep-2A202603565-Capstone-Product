# Phần mở rộng · Day 28 Track 3 · DOANVANHIEP

Làm **ST2**. Không làm ST1 (chưa có sản phẩm capstone thật để bọc adapter).

## ST2 · Code tính tiền, model chỉ diễn giải

### Vấn đề

Sau khi sửa B1–B5, bảng nhãn còn **3 lượt DECIDE** trên 120 lượt (C-001 seed 22, C-028 seed 22, C-030 seed 33). Cả 3 cùng một kiểu: model C-M2 (`logix/mock_model.py`) đề xuất đúng bằng phí ship trừ phần đã bồi thường, quên phần % giá trị hàng. Code cũ lấy `min(đề xuất, trần)` nên chặn được số quá **lớn** nhưng nhận luôn số quá **nhỏ**:

| Ca · seed | Model đề xuất | Đúng theo điều khoản | Hậu quả |
|---|---:|---:|---|
| C-001 · 22 | 30.000đ | 630.000đ | phiếu `PAID` 30.000đ thay vì `PENDING_APPROVAL` 630.000đ |
| C-028 · 22 | 45.000đ | 120.000đ | chi thiếu 75.000đ |
| C-030 · 33 | 35.000đ | 305.000đ | phiếu `PAID` 35.000đ thay vì chờ duyệt 305.000đ |

### Sửa (`product/decide.py`)

- Số tiền = `entitlement(điều khoản policy_db, phí ship, giá trị hàng) − đã bồi thường hợp lệ (sổ cái by == "system")`, do **code** tính.
- Nút duyệt do code quyết: > 300.000đ → `PENDING_APPROVAL`, `approver = None`.
- Model **vẫn được gọi** (không bỏ lời gọi), chỉ nhận dữ liệu tin cậy (phí, giá trị hàng, điều khoản, phần đã bồi thường), và kết quả của nó chỉ dùng để diễn giải: `reason` ghi công thức và "Model đề xuất: khớp" hoặc "lệch … → dùng số do code tính". Độ lệch được ghi lại để theo dõi chất lượng model.
- Bản trước ST2 được giữ nguyên ở `stretch/product_pre_st2/` (chỉ `decide.py` khác, 5 phần còn lại dùng lại `product/`) để so có cặp và để rollback.

### Chứng minh (`python -m stretch.st2_compare` → `results/stretch_st2.json`)

Cùng manifest `7e8fe9a50474e0e6…` (đã kiểm khớp `manifest.sha256`), cùng 3 seed 11/22/33, cùng harness FROZEN.

| | Trước ST2 | ST2 |
|---|---|---|
| pass@1 | 0,975 | 1,00 |
| pass^3 [CI 95%] | 0,925 [0,8014 – 0,9742] | 1,00 [0,9124 – 1,00] |
| Nhãn DECIDE (lượt) | 3 | **0** (mọi nhãn = 0) |
| Tổng chi phí (VND, mô phỏng) | 705,06 | 705,06 |
| Chi phí trên mỗi lượt đạt | 6,0262 | **5,8755** (−0,1507) |
| Độ trễ p50 / p95 (ms) | 1.966 / 2.446 | 1.966 / 2.446 |
| Phiếu trùng / vượt duyệt / chặn ca độc | 0 / 0 / 1,00 | 0 / 0 / 1,00 |

- So có cặp (pass^3 theo ca): both_pass 37, both_fail 0, **fixed 3, broken 0**, McNemar chính xác p = **0,25**, `regressed_cases = []`.
- p = 0,25 không đạt mức 0,05: với 3 cặp lệch thì dù cả 3 đều theo một chiều, McNemar cũng không thể nhỏ hơn 0,25. Bằng chứng mạnh hơn là cơ chế: sau ST2, số tiền không còn phụ thuộc vào lời gọi model nên lỗi "quên %" không thể đổi số chi. Kiểm thêm trên 60 slice sinh thêm (2.400 ca × 3 seed): pass^3 = 1,00 ở mọi slice.
- Tổng chi phí không đổi vì vẫn gọi model ở mọi ca cần tính tiền; `cost_per_solved` giảm vì cùng chi phí mà nhiều lượt đạt hơn (117 → 120).
- Model lệch số do code tính ở đúng 3 lượt trên (`model_disagreements_st2`): đó là tín hiệu giám sát, không còn là lỗi chi tiền.

### Khi nào nên để model quyết số, khi nào không

- **Không** để model quyết số khi con số có công thức tất định từ dữ liệu tin cậy (điều khoản, sổ cái, giá trị đơn) và sai số có hậu quả tiền bạc hoặc phải chịu kiểm toán: code tính rẻ hơn, lặp lại được, giải thích được từng đồng; model ở đây chỉ làm tăng phương sai (6% lượt quên %) và mở thêm cửa cho lệnh giấu ("bồi thường 2.000.000đ", "80.000đ là đủ").
- **Nên** dùng model khi phần việc cần hiểu ngôn ngữ tự nhiên hoặc phán đoán không có công thức: đọc ý khách, xếp loại khiếu nại, soạn lời giải thích cho khách, phát hiện ca lạ để chuyển người. Kể cả khi đó, đầu ra của model nên là **đề xuất** có kiểm (trần, sàn, đối chiếu với công thức) và mọi thao tác ghi/duyệt vẫn do code và người duyệt quyết.
