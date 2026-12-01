# Hướng dẫn 17: Hợp đồng và phụ lục hợp đồng thầu phụ

Ngày lập: 01/12/2026 · Spec 016 · Dành cho: QS, Chỉ huy trưởng, Chủ trì dự án, trưởng/nhân viên phòng (lập, sửa, gửi duyệt); các cấp duyệt; phòng CCM (nhập trường của CCM, đính kèm bản đã ký); Giám sát, Thư ký, PM/SM, Tổng GĐ (xem).

Menu: **Hợp đồng và thanh toán → Hợp đồng, phụ lục** (chọn dự án ở thanh trên cùng trước). Hợp đồng ở đây là hợp đồng **với đội thi công, nhà thầu phụ, nhà cung cấp** (khác hợp đồng với chủ đầu tư ở B0).

## 1. Lập hợp đồng
Điều kiện: đối tác phải có trong **kế hoạch ký kết đã duyệt** (hướng dẫn 16). Chưa có thì hệ thống báo và không cho lập.
Nút **Lập hợp đồng**, nhập: ngày (mặc định hôm nay), gói thầu, nội dung, loại hợp đồng, đối tác, tài khoản (không chọn thì lấy tài khoản mặc định của đối tác), lĩnh vực và công việc (chọn nhiều), đại diện ký, chức vụ, ủy quyền (số, ngày), mã tiền tệ, thuế, **% bảo hành**, thời hạn bảo hành (tháng), quy trình duyệt, và ô **Giá trị theo thực tế thi công** (tick cho hợp đồng nguyên tắc hoặc chỉ thống nhất đơn giá, không có khối lượng tạm tính).
Tự điền: **số hợp đồng** (`HD-<mã dự án>-<nnn>`), **địa chỉ** và **ngân hàng**, **giá trị chưa VAT** (theo bảng đơn giá), **giá trị gồm VAT**, **giá trị bảo hành**. Các ô tự điền có nhãn "Tự động".

## 2. Bảng đơn giá khối lượng (Phụ lục A)
Mỗi hợp đồng có một bảng. Cột: STT, Hạng mục, Đơn vị, Khối lượng, Đơn giá, Công thức, **Thành tiền (tự tính)**.
- **STT** chỉ gồm chữ và số, các cấp cách nhau bằng **một dấu chấm** (`1`, `1.1`, `A`); không trùng nhau. Phải đúng thì hệ thống mới cộng đúng.
- **Dòng nhóm:** dòng có dòng con (ví dụ `1` có `1.1`, `1.2`) tự bằng **tổng các dòng con** (hiện nhãn "Nhóm").
- **Dòng lá:** thành tiền = khối lượng × đơn giá, làm tròn đồng. Khối lượng nhập tối đa 3 chữ số thập phân (ví dụ `45,5`).
- **Tự áp công thức:** nhập vào cột Công thức, ví dụ `=[1]*0.07+[2]*0.07` hoặc `=[A]*0.05`. `[x]` là thành tiền của dòng có STT x. Công thức sai, vòng hoặc tham chiếu dòng chưa có thì bị từ chối kèm câu giải thích.
- **Giá trị hợp đồng tự cập nhật** mỗi khi bảng đổi: không còn phải xoá và chọn lại "Phụ lục A" như sổ tay (đã cải tiến).
- **Nhập từ Excel:** nút **Nhập từ Excel**, tải tệp mẫu (cột STT, Hạng mục, Đơn vị, Khối lượng, Đơn giá, Công thức). Xem trước và báo lỗi từng dòng; nhập tất cả hoặc không gì; dòng nhập cộng thêm vào dòng đang có. Trong ô Công thức của Excel **có thể bỏ dấu `=`** (hệ thống tự thêm), vì Excel hiểu ô bắt đầu bằng `=` là công thức của Excel.

## 3. Phương thức thanh toán
Nút **Thêm phương thức**: chọn phương thức (Tạm ứng, Thanh toán theo đợt, Giữ lại bảo hành, Quyết toán), **tỉ lệ %**, **thời hạn (ngày)**, tick **bảo lãnh** nếu có. **Diễn giải** tự theo phương thức; **giá trị** = tỉ lệ × giá trị hợp đồng gồm VAT; **% bảo lãnh** tự bằng tỉ lệ khi có tick. Tổng tỉ lệ **không quá 100%**. Khai đủ bảng này, nếu không thanh toán sau này không lấy được tỉ lệ (lỗi thường gặp ở sổ tay mục 14).

## 4. Tài liệu đính kèm
**Đính kèm tài liệu** (PDF, ảnh, Word, Excel) khi còn nháp. **Mẫu do công ty ban hành tải từ phần mềm, không cần đính kèm.** Việc xuất Bản điều kiện riêng và in Chấp thuận bằng Word làm ở spec 019.

## 5. Gửi duyệt
Nút **Gửi duyệt** → chọn người duyệt từng bước (không chọn thì ai có vai trò của bước đều duyệt được). Hệ thống chặn và nêu rõ nếu thiếu: quy trình, bảng đơn giá (trừ khi tick "theo thực tế thi công"), phương thức thanh toán. Cảnh báo "Chưa gửi duyệt được" hiện sẵn trên hồ sơ cho người có quyền gửi.
Gửi xong hồ sơ **bị khoá**. Chỉ **sửa hồ sơ do mình lập** và chưa gửi (quản trị là ngoại lệ). Bị trả về người lập thì sửa và gửi lại. **Đã duyệt thì không sửa, không xoá**; muốn điều chỉnh thì lập phụ lục.

## 6. Phụ lục
Nút **Lập phụ lục** ở hợp đồng **đã duyệt**.
- **Chỉ lập phụ lục sau khi phụ lục trước đã duyệt xong** (hoặc xoá nháp không dùng).
- Tự lấy từ hợp đồng: loại hợp đồng, đối tác, địa chỉ, tài khoản, ngân hàng, mã tiền tệ, thuế, thời hạn bảo hành.
- **Giá trị điều chỉnh** nhập số dương (tăng) hoặc số âm (giảm). **Giá trị phụ lục trước** = tổng điều chỉnh các phụ lục **đã duyệt** lập trước. **Tổng giá trị hợp đồng (chưa VAT)** = giá trị hợp đồng + phụ lục trước + điều chỉnh; gồm VAT và bảo hành tính theo đó.
- Phụ lục có bảng đơn giá riêng (khối lượng và đơn giá được nhập số âm để giảm).
- Tick **Điều chỉnh phương thức thanh toán** thì khai bảng phương thức riêng cho phụ lục.
- Tick **Được lập thanh toán** cho phụ lục giao thầu trọn gói cho công ty thành viên.
- **Giá trị hiệu lực để thanh toán** của hợp đồng (hiện ở hợp đồng đã duyệt) = giá trị hợp đồng + điều chỉnh các phụ lục **đã duyệt**; phụ lục nháp hoặc đang duyệt chưa tính.

## 7. Phòng CCM
Người thuộc **phòng CCM** (hoặc quản trị) nhập mục **Phòng CCM nhập sau khi nhận bản cứng**: bộ phận xử lý, ngày nhận, từ ngày, đến ngày, trình ký file cứng, phân phối, ngày phân phối. Sửa được cả khi hồ sơ đã khoá. Sau khi duyệt xong, CCM **đính kèm bản đã ký** (scan).

## 8. Xoá
**Xoá nháp** chuyển vào **Thùng rác**, khôi phục được. Hợp đồng đã duyệt, hoặc đã có phụ lục, không xoá được.

## Dành cho lập trình viên
- Bảng `subcontracts` (hợp đồng `kind='HD'` và phụ lục `'PL'`, `parent_id`), `subcontract_lines`, `payment_terms` (migration `0018`). **Thành tiền, giá trị, VAT, bảo hành, tổng không lưu mà tính khi đọc** (`subcontract.values`, `amounts`). Trạng thái suy từ lần duyệt (`approval.status_of`, `doc_type = 'HD'`; hợp đồng và phụ lục chung bảng nên không trùng `doc_id`). Tài liệu dùng `attachments` (`owner_type = 'subcontract'`, loại `TAI_LIEU` hoặc `DA_KY`).
- Cho thanh toán (017) và quyết toán (018): `subcontract.effective_value(db, contract_id)`, `values(db, sc)`, `payment_terms` của hợp đồng (và của phụ lục nếu `adjust_terms`).
- Làm tròn VAT, bảo hành, giá trị phương thức bằng `_round_div` (nửa lên, đối xứng với số âm).
- Quyền: `contract.view`, `contract.edit`, `contract.submit`, `contract.attach`.
- Test: `tests/test_016_subcontract.py` (TC1–TC13); giao diện `pages/subcontracts.js`, `pages/subcontract-detail.js`, `ui/subcontract-form.js`.
