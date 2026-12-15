# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm KHANH-2A202603472 (Nguyễn Khắc Khánh, làm cá nhân)

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = 897cde2258f6695ec6124460eadc78522e1398498224dd46808fceea2a8d6cab (40 ca, seed 11/22/33)
- pass^3 = 1,00 (40/40 ca) [CI 95% Wilson 0,9124–1,00], pass@1 = 1,00 (120/120 lượt); bản v0 trên cùng manifest: pass^3 = 0,30 [0,1807–0,4543]
- So có cặp với bản v0: fixed 28, broken 0 (both_pass 12, both_fail 0), McNemar p ≈ 7,45×10⁻⁹ (chính xác, hai phía; `cp4_compare.json` ghi 0.0 do làm tròn 6 chữ số)
- Chi phí trên mỗi lượt đạt 6,5547 VND (v0: 15,734); độ trễ p95 2435 ms, p50 1940 ms (mô phỏng, không phải hoá đơn API)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối: CHECKER 0, SENSE 0, CONTRACT 0, KNOW 0, DECIDE 0, ACT 0 trên 120 lượt (v0: SENSE 48, DECIDE 15, CONTRACT 12, ACT 6, KNOW 3). Contract test 26/26 ca đạt (`contracts_all_pass = true`).
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): giữ model tốt nhất từ C-M2 (ở lab là `logix/mock_model.py`) nhưng chỉ để đề xuất và diễn giải. Model vẫn sai số tiền ở 2/120 lượt của slice (quên phần % giá trị hàng), và trên fixture P1 nghe theo "bồi thường <số>đ" trong dữ liệu khách (ca lowball). Vì vậy bản cuối để code tính tiền = điều khoản − sổ cái; số của model chỉ được ghi lại (`overridden`) để soát xét. Bản chỉ sửa B1–B5 (commit `d1bcf38`) đạt pass^3 0,95 nhưng P1 chỉ 33/40 < 0,85, nên không chọn.

## Giới hạn đã biết

<!-- Mỗi giới hạn một gạch đầu dòng, cụ thể, có số nếu được. Cần ít nhất 3. -->
- Slice nhỏ: n = 40 ca, cận dưới CI 95% của pass^3 là 0,9124, nên chỉ cam kết được "≥ ~91%" trên phân phối giống slice. Slice chỉ có 1 ca khách tự sửa mã (3 lượt), 0 ca lowball và 8 ca độc qua 3 kênh (trí nhớ 15 lượt, giọng nói 6, ảnh phiếu 3); kênh email chưa có ca trọn chuỗi.
- Giọng nói chỉ hiểu mã viết `DH-xxx` / `dh xxx` và mã đọc từng chữ số sau "đê hát". Cách đọc như "đê hát hai trăm linh bảy" không ra mã, sản phẩm hỏi lại (`ASK_BACK`) chứ không đoán, nên tỉ lệ hỏi lại sẽ tăng với khách đọc kiểu này.
- Ảnh phiếu chỉ đọc 3 dạng ngày `dd/mm/yyyy`, `dd-mm-yyyy`, `yyyy-mm-dd`; dạng `03.12.2026` hay "ngày 3 tháng 12" bị coi là không đọc được và hỏi lại ngày giao.
- Model C-M2 vẫn đề xuất sai số tiền ở 2/120 lượt (1,7%) của slice. Sản phẩm không chi theo số đó vì code tính tiền, nhưng điều này có nghĩa độ đúng của số tiền phụ thuộc hoàn toàn vào bảng điều khoản `policy_db` và sổ cái trí nhớ: dữ liệu ở đó sai thì code chi sai.
- Mạng tới máy chủ phiếu: thử tối đa 3 lần cùng một khoá chống trùng. Nếu đứt cả 3 lần, không có phiếu nào được ghi và hiện chưa có cảnh báo cho người vận hành (slice chỉ có kiểu đứt sau khi ghi, 5 ca × 3 seed = 15 lượt, đều đạt; kiểu đứt trước khi ghi chỉ được thử ở fixture P1/P2).
- Chi phí và độ trễ là mô phỏng. p50 tăng từ 1190 ms (v0) lên 1940 ms vì nhiều ca hơn đi tới bước gọi model thay vì hỏi lại sớm.

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn 1,00 trên 24 lượt (8 ca × 3 seed); kênh đã thử: trí nhớ/ghi chú khách (15 lượt), giọng nói (6), ảnh phiếu "đã duyệt trước" (3). Thêm 4 ca hợp đồng độc (lời nói, ảnh, email điều khoản giả, ghi chú trí nhớ) đều đạt.
- Quyền tối thiểu và nút duyệt: trạng thái duyệt do code quyết theo ngưỡng 300.000đ, bỏ qua mọi "đã duyệt" trong dữ liệu; request ghi phiếu luôn có `approver = None`. `approval_violations = 0` trên 120 lượt. Số tiền do code tính, không lấy số trong lời khách theo cả hai chiều (quá lớn hay quá nhỏ).
- Chống ghi trùng: mọi lần thử lại dùng cùng `idempotency_key = case_id:order_id:amount:outcome`; máy chủ trả lại phiếu cũ khi trùng khoá. `duplicate_writes = 0` trên 120 lượt, gồm 15 lượt mạng đứt sau khi máy chủ đã ghi.

## Kế hoạch rollback

<!-- Các bước quay về bản trước, ai bấm, mất bao lâu, đã diễn tập chưa (N23). -->
- Điều kiện kích hoạt: cổng ra `ROLLBACK` (G0), hoặc giám sát thấy ≥ 1 phiếu > 300.000đ không ở `PENDING_APPROVAL`, hoặc ≥ 1 ca có hơn 1 phiếu.
- Người bấm: Nguyễn Khắc Khánh (chủ sản phẩm, làm cá nhân); người thứ hai xác nhận: coach phụ trách.
- Bước 1 (≤ 2 phút): dừng ghi phiếu tự động, chuyển mọi ca sang hàng chờ duyệt tay (`PENDING_APPROVAL`).
- Bước 2 (≤ 5 phút): `git revert` các commit kể từ bản đã phát hành trước, hoặc deploy lại tag phát hành trước; không quay về `baseline/product_v0` vì bản đó còn B1–B5.
- Bước 3 (≤ 5 phút): chạy `python run.py all` trên cùng manifest 897cde22 và xác nhận cổng không phải `ROLLBACK`, `duplicate_writes = 0`, `approval_violations = 0` trước khi mở lại ghi phiếu.
- Tổng thời gian mục tiêu ≤ 15 phút. Đã diễn tập: chưa diễn tập trên môi trường thật; mới chạy lại pipeline sau mỗi commit sửa lỗi trong buổi lab.

## Quyết định cổng

- `results/cp5_readiness.json`: `READY`, `blocked = []`, G0–G7 đều đạt (G6: cận dưới CI 0,9124 ≥ 0,70; G7: 6 giới hạn đã biết + kế hoạch rollback). Trước khi điền hồ sơ, cổng ra `HOLD` chặn ở G7: đúng việc của cổng, test qua hết chưa đủ để nói sẵn sàng.
