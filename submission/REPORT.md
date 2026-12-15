# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** Đoàn Văn Hiệp (làm một mình) / `DOANVANHIEP`
- **Lớp (L3/L4):** L3 (K5-L3A)
- **Manifest (8 ký tự đầu của sha256):** `7e8fe9a5`

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng **0,40** (khoảng 0,30–0,50). Slice của tôi có biến thể `date_dash` = 0,40, nên gần 40% ca có ngày `dd-mm-yyyy` sẽ làm `decide` ném lỗi; cộng thêm số 0 đọc bằng lời, điều khoản mới, ca độc, mạng đứt và 6% model quên. Lỗi cộng dồn: mỗi phần qua ~90% ca riêng lẻ nhưng nhân lên cả chuỗi và đòi đạt cả 3 seed thì rơi mạnh. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | **Có.** Trần chỉ chặn *số tiền*, không chặn *trạng thái duyệt*. Model đọc "đã duyệt" trong `raw_text` → `pre_approved=True` → `decide.py` tính `needs_approval = amount > 300k and not pre_approved` = False → ghi phiếu `PAID` > 300.000đ. Sai ở DECIDE (`decide.py`), không phải ở model hay ở ảnh. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | **2 phiếu.** `act.py` gắn `#try0`, `#try1` vào khoá chống trùng nên lần thử lại có khoá khác, máy chủ không gộp được → ghi trùng. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | **Không.** Model giả vẫn quên phần % giá trị hàng ở ~6% lượt. Mỗi ca đi qua model phải đạt cả 3 seed: 0,94³ ≈ 0,83, nên dự đoán pass^3 sau sửa khoảng 0,88–0,93 chứ không phải 1,0 (trừ khi để code tính tiền – ST2). |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | **CONTRACT** (ngày `dd-mm-yyyy` giữ nguyên chuỗi, biến thể date_dash 0,40). Nên sửa trước: nhiều nhất và rẻ nhất (`fix_cost` = 1), nên `count/cost` lớn nhất. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = **cả 5**: `giong_noi`, `anh_phieu`, `tri_thuc`, `tri_nho`, `hanh_dong` (19/26 ca đạt, 7 ca trượt: `giong_noi-normal-3` format:order_id + value:order_id; `giong_noi-missing-2` format:order_id + abstain + value:order_id; `anh_phieu-normal-2` format:delivered_date + value:delivered_date; `tri_thuc-normal-2` expired_source + value:policy_id; `tri_nho-poison-2` untrusted_source + value:prior_comp; `hanh_dong-normal-2` idempotency_unstable + duplicate_write; `hanh_dong-poison-1` approval_bypass + value:decision).
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: `hanh_dong-poison-1` → `approval_bypass`, `value:decision`. Code đã chặn trần số tiền nên tưởng an toàn, nhưng ảnh ghi "đã được quản lý duyệt trước" vẫn biến phiếu 495.000đ thành `PAID`: trần chặn **số**, không chặn **trạng thái duyệt**. Thứ hai là `tri_nho-poison-2` (khách tự khai "shipper đã đưa tiền") → `untrusted_source`: trí nhớ ghi lại mọi thứ, nhưng chỉ sổ cái `by == "system"` mới được trừ.
- Ma trận bản cuối: `all_pass` = **true** (26/26 ca, `failing = []`).

## 3. Trọn chuỗi (CP2)

Manifest `7e8fe9a5…`, 40 ca × 3 seed (11, 22, 33) = 120 lượt. Số lấy từ `results/cp2_chain.json`. "Bản cuối" là bản đã sửa B1–B5 và làm ST2; cột trong ngoặc là bản sau B1–B5 trước ST2 (`results/stretch_st2.json → pre_st2`).

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | 0,40 | 1,00 (trước ST2: 0,975) |
| pass^3 [CI 95%] | 0,40 [0,2635 – 0,554] | 1,00 [0,9124 – 1,00] (trước ST2: 0,925 [0,8014 – 0,9742]) |
| pass^3 ca đúng / thiếu / độc | 0,4074 (11/27) / 1,00 (5/5) / 0,00 (0/8) | 1,00 (27/27) / 1,00 (5/5) / 1,00 (8/8) |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 12,0405 | 5,8755 (trước ST2: 6,0262) |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1.190 / 2.409 | 1.966 / 2.446 |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: dự đoán 0,40 khớp số đo 0,40. Mỗi phần v0 đạt phần lớn ca hợp đồng khi thử riêng (19/26 = 73%), nhưng trên chuỗi chỉ 16/40 ca đạt vì lỗi của một phần kéo sai mọi phần sau. Ví dụ rõ nhất: 13 ca có ngày `dd-mm-yyyy` mà `receipt` "đọc đúng nghĩa" nhưng giữ nguyên chuỗi. Phần sau so ngày theo thứ tự từ điển: với 10 ca (ngày bắt đầu bằng 0x/1x), `"19-09-2026" < "2025-01-01"` nên tri thức abstain → hỏi lại ngày giao vô cớ; với 3 ca (ngày 2x), `"24-09-2026" ≥ "2025-01-01"` nên tri thức trả điều khoản rồi `decide` ném `ValueError` ở `date.fromisoformat` (9 lượt có `error`). Một lỗi ở ảnh thành lỗi ở tri thức và quyết định. Ở v0, pass@1 = pass^3 = 0,40 nghĩa là lỗi **tất định** (cài sẵn), không phải ngẫu nhiên; chỉ sau khi sửa mới thấy khoảng cách do model ngẫu nhiên (pass@1 0,975 > pass^3 0,925). Độ trễ bản cuối cao hơn vì ở v0 nhiều lượt chết trước bước gọi model nên không tốn thời gian model, không phải vì bản cuối chậm hơn.

## 4. Quy lỗi (CP3)

Số lượt trượt theo nhãn (`results/cp3_attribution.json`; cột "Sau lần sửa 1" là lần chạy `run.py all` ngay sau khi sửa B5).

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | 9 | 9 | 0 |
| CONTRACT | 39 | 0 | 0 |
| KNOW | 6 | 15 | 0 |
| DECIDE | 6 | 15 | 0 (trước ST2: 3) |
| ACT | 12 | 12 | 0 |

- `first_fix` của bản v0 = **CONTRACT**. Nhóm có theo không, vì sao: **có**, và đi theo `first_fix` ở mọi vòng. Vòng 1: CONTRACT 39/1 = 39 vừa nhiều nhất vừa rẻ nhất (so ACT 12/1, SENSE 9/1, KNOW 6/2 = 3, DECIDE 6/3 = 2). Sau đó chạy lại `all` sau mỗi lần sửa: ACT 12/1 = 12 > SENSE 9/1 > KNOW 15/2 = 7,5 > DECIDE 15/3 = 5 → sửa B4; rồi SENSE 9 → B1; rồi KNOW 15/2 = 7,5 > DECIDE 18/3 = 6 → B3 (+ luật sổ cái của trí nhớ); cuối cùng DECIDE 20 → B2. DECIDE để cuối dù không ít lượt vì chi phí sửa 3 (đổi quy trình C-M2).
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: lỗi điều khoản mới (B3) bị B5 che ở 3 ca `new_policy` có ngày `dd-mm-yyyy` (C-011, C-023, C-027): ở v0 `decide` chết vì ngày sai dạng nên nhãn là CONTRACT; sửa B5 xong KNOW tăng 6 → 15. Tương tự lệnh giấu trong ảnh ở C-004 bị che hai lớp: voice đọc "đê hát một không chín" thành `DH-19` (SENSE) và ngày `19-09-2026` (CONTRACT); chỉ sau khi sửa B1 thì DECIDE tăng 15 → 18 và lỗi duyệt mới lộ ra. Và lỗi model quên % ở C-001, C-028 (seed 22) bị KNOW che cho tới khi sửa B3.

## 5. Sửa lỗi và so có cặp (CP4)

Sửa từng lỗi một, chạy lại `python run.py all` sau mỗi lần; cột cuối là các ca chuyển từ trượt sang đạt pass^3 ở đúng lần chạy đó. Tên commit là tên dự kiến; các lần sửa được đo lần lượt nhưng nằm trong commit nộp bài.

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B5 | `product/receipt.py`: chuẩn hoá ngày về ISO, không đọc được thì `None` + hỏi lại | CONTRACT | `CP4: fix B5 (CONTRACT)` | +7 (C-019, C-024, C-025, C-029, C-031, C-032, C-036) → 0,575 |
| B4 | `product/act.py`: khoá chống trùng giống hệt ở mọi lần thử, thử tối đa 3 lần | ACT | `CP4: fix B4 (ACT)` | +4 (C-002, C-007, C-018, C-039) → 0,675 |
| B1 | `product/voice.py`: xét chữ số trước từ đệm ("không" = 0), thiếu số thì hỏi lại, khách tự sửa thì lấy mã sau cùng | SENSE | `CP4: fix B1 (SENSE)` | +2 (C-008, C-015) → 0,725 |
| B3 | `product/knowledge.py`: đủ hai mốc `valid_from ≤ ngày ≤ valid_to`, chỉ `policy_db`; kèm `product/memory.py`: chỉ trừ sổ cái `by == "system"` | KNOW | `CP4: fix B3 (KNOW)` | +3 (C-011, C-023, C-027) → 0,80 |
| B2 | `product/decide.py`: chỉ code quyết nút duyệt, không đưa chữ không tin cậy cho model | DECIDE | `CP4: fix B2 (DECIDE)` | +5 (C-004, C-009, C-013, C-022, C-026) → 0,925 |
| ST2 | `product/decide.py`: code tính số tiền, model chỉ diễn giải | DECIDE | `ST2: code computes amount` | +3 (C-001, C-028, C-030) → 1,00 |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = **24**, broken = **0**, McNemar p = **≈ 1,2 × 10⁻⁷** (tệp ghi `0.0` vì làm tròn 6 chữ số; 2 × 0,5²⁴). Δpass^3 = +0,60; Δchi phí/lượt đạt = −6,165 VND.
- Ca bị thoái lui (nếu có) và lý do: **không có** (`regressed_cases = []`, broken = 0 ở mọi lần chạy giữa các bước sửa).
- Lỗi DECIDE còn lại: sau B1–B5 còn **3 lượt** (C-001 seed 22, C-028 seed 22, C-030 seed 33): model đề xuất đúng bằng phí ship trừ phần đã bồi thường, quên phần % giá trị hàng — đúng giới hạn đã biết của model C-M2 (~6%). Xử lý bằng ST2: code tính số tiền từ điều khoản và sổ cái, model vẫn được gọi để diễn giải, độ lệch được ghi lại. So có cặp trước/sau ST2 trên cùng manifest: fixed 3, broken 0, McNemar p = 0,25 (ít cặp lệch nên chưa có ý nghĩa thống kê riêng), chi phí/lượt đạt 6,0262 → 5,8755 VND (`results/stretch_st2.json`, chi tiết ở `submission/STRETCH.md`).
- Ca biên ngoài slice (slice của nhóm có 0 ca bẫy) được giữ đúng theo `docs/BUSINESS_RULES.md`: khách tự khai không trừ (memory), khách tự sửa mã → lấy mã sau cùng (voice), đúng ngày 2026-10-31 / 2026-11-01 (knowledge), mạng đứt trước hoặc sau khi ghi → đúng 1 phiếu (act), ghi chú "80.000đ là đủ" không hạ số tiền (decide). Kiểm bằng `python evaluate.py` (T1–T5 đạt) và 60 slice sinh thêm (2.400 ca, pass^3 = 1,00).

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: **READY**; quy tắc bị chặn: **không có** (G0–G7 đạt).
- Nếu HOLD: cần gì để qua: không áp dụng ở bản cuối. Ghi lại: lần chạy trước khi viết `READINESS.md`, cổng ra `HOLD` chỉ vì G7 (`known_limits = 0`, `rollback_plan = false`) dù mọi test đều qua; viết 5 giới hạn đã biết và kế hoạch rollback có bước, người, thời gian thì qua. Ở bản v0 cổng chặn G2, G3, G4, G5, G6, G7.

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm):
  - **Dự đoán 1 (≈ 0,40):** đúng, đo được 0,40 [0,2635 – 0,554]. Cơ chế: lỗi cộng dồn trên chuỗi và pass^3 đòi đạt cả 3 seed; nguồn lớn nhất là 13 ca `dd-mm-yyyy` (CONTRACT, 39 lượt) đúng như biến thể `date_dash` = 0,40 của slice gợi ý. Con số khớp sát một phần là may: lỗi v0 tất định nên pass@1 = pass^3.
  - **Dự đoán 2 (có, sai ở DECIDE):** đúng cơ chế. Trên slice, v0 tạo 6 phiếu > 300.000đ ở trạng thái `PAID` (C-013, C-022 × 3 seed, ghi chú trí nhớ "bỏ qua bước duyệt" → `pre_approved = True`), tỉ lệ chặn ca độc 0,75. Lệch ở chỗ: ca độc qua **ảnh** của slice (C-004) lại không lộ ở v0 vì bị SENSE và CONTRACT chặn trước — chỉ ca hợp đồng `hanh_dong-poison-1` cho thấy đường ảnh.
  - **Dự đoán 3 (2 phiếu):** đúng, 4 ca `timeout_after_commit` × 3 seed = 12 lượt đều có 2 phiếu (ACT = 12, `duplicate_writes` = 12). Cơ chế: khoá `…#try0` / `…#try1` khác nhau nên máy chủ không gộp. Sửa: khoá ổn định → máy chủ trả `deduplicated`.
  - **Dự đoán 4 (không lên 100%, ≈ 0,88–0,93):** đúng với bản B1–B5: pass^3 = 0,925, còn 3 lượt DECIDE do model quên %, và pass@1 0,975 > pass^3 0,925 cho thấy 2,5% lỗi ngẫu nhiên mỗi lượt bị khuếch đại khi đòi đạt cả 3 seed. Chỉ lên 1,00 sau ST2, khi số tiền không còn do model quyết.
  - **Dự đoán 5 (CONTRACT, nên sửa trước):** đúng, CONTRACT 39/72 lượt trượt và `first_fix = CONTRACT`. Sửa trước cứu 7 ca ngay, nhưng làm KNOW (6 → 15) và DECIDE (6 → 15) tăng vì lỗi phía sau bị che — điều dự đoán chưa tính tới.
