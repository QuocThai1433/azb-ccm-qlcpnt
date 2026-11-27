# Hướng dẫn 12: Thư viện mẫu

Ngày lập: 27/11/2026 · Spec 012 · Dành cho: mọi người dùng (xem, tải về); quản trị viên, Phòng dự thầu và phòng CCM (thêm, sửa, xoá).

**Thư viện mẫu** là nơi để file mẫu **dùng chung cho cả công ty**, xếp theo từng bước quản lý chi phí. Ví dụ: BOQ mẫu của chủ đầu tư, điều kiện thanh toán mẫu, hợp đồng và BOQ mẫu ở bước **B0 Hợp đồng & bàn giao**. Người dựng phần mềm nhìn thư viện để biết mẫu nào dùng cho phần nào của bước nào.

Khác với **tệp đính kèm** ở B0 (hồ sơ thật của **một** dự án): thư viện mẫu không thuộc dự án nào.

## 1. Mở thư viện
Menu bên trái, nhóm **Chung** → **Thư viện mẫu**. Bên trái là cây thư mục, bên phải là file của thư mục đang chọn.

- Có sẵn 8 thư mục gốc **B0 đến B7**. Tên và vị trí của 8 thư mục này **không đổi, không xoá được**.
- Số nhỏ cạnh tên thư mục là số file trong thư mục đó (gồm cả thư mục con).
- Trên điện thoại, cây thư mục thu lại thành một **ô chọn thư mục**.
- Ai không có vai trò nào và không thuộc phòng CCM thì **không thấy** mục này.

## 2. Ai làm được gì
| Việc | Ai |
|---|---|
| Xem thư mục, tải file về | Mọi người có ít nhất một vai trò, hoặc thuộc phòng CCM, hoặc là quản trị viên |
| Tạo, đổi tên, xoá thư mục; tải file lên; sửa ghi chú; xoá file | **Quản trị viên**, người có vai trò **Phòng dự thầu** (ở ít nhất một dự án), người thuộc **phòng CCM** |

Người chỉ được xem sẽ **không thấy** các nút tạo, tải lên, xoá.

## 3. Tạo và sắp xếp thư mục
1. Chọn thư mục cha (ví dụ **B0 Hợp đồng & bàn giao**).
2. Bấm **Thư mục mới**, gõ tên, bấm **Tạo thư mục**.
3. **Đổi tên** hoặc **Xoá thư mục** có ở thư mục con (không có ở thư mục gốc B0–B7).

Quy tắc tên: 1 đến 100 ký tự, không dùng `\ / : * ? " < > |` hay `..`; **không trùng tên** trong cùng một thư mục (không phân biệt hoa thường). Thư mục lồng tối đa **4 cấp** kể cả thư mục gốc. Quá 4 cấp thì nút **Thư mục mới** không hiện.

Hệ thống không tạo sẵn thư mục con: mỗi nhóm tự đặt tên theo cách làm của mình.

## 4. Tải file lên
1. Chọn thư mục đích.
2. Kéo file vào khung **Chọn tệp** hoặc bấm **Chọn tệp** (chọn được nhiều file một lần, tối đa **20 file**).
3. Gõ ghi chú cho từng file nếu cần (không bắt buộc, tối đa 500 ký tự).
4. Bấm **Tải … file lên**.

**Loại file nhận:** pdf, xlsx, **xlsm**, xls, docx, doc, dwg, png, jpg. Tối đa **50 MB** mỗi file. Hệ thống kiểm theo **nội dung** file, nên đổi đuôi `.exe` thành `.pdf` vẫn bị từ chối.

**Về file xlsm (có macro):** thư viện mẫu là nơi duy nhất nhận đuôi này (BOQ của chủ đầu tư thường là `.xlsm`). Máy chủ **chỉ lưu và cho tải về, không mở và không chạy macro**. Máy người tải về mở bằng Excel sẽ có cảnh báo macro của Office như thường lệ.

**Không tải số liệu thật.** Trên ô tải lên có dòng nhắc cố định: *Chỉ tải file mẫu đã ẩn số liệu thật (giá, tên đối tác, thông tin cá nhân).* Người tải chịu trách nhiệm ẩn thông tin nhạy cảm; hệ thống không tự quét. Hồ sơ thật của từng dự án đưa vào tệp đính kèm ở B0.

**File trùng:** nếu một file giống hệt (cùng mã băm) đã có ở **bất kỳ** thư mục nào, hệ thống hỏi "File … đã có trong thư viện" kèm tên thư mục đang chứa. Bấm **Vẫn tải** để thêm bản nữa, hoặc **Huỷ**.

Mỗi file được xử lý riêng: file lỗi (sai loại, quá lớn...) báo riêng bằng thông báo màu đỏ, các file khác vẫn được lưu.

## 5. Xem, tải về, ghi chú, xoá file
- Bảng file có tên, loại, dung lượng, ghi chú, người tải, lúc tải. Chọn **Sắp xếp** theo tên hoặc mới tải trước.
- **Bấm tên file** (từ 27/11/2026): PDF và ảnh (png, jpg) mở xem ở tab mới; loại khác (xlsm, xlsx, docx, dwg...) trình duyệt không xem trực tiếp được nên bấm tên là tải về. **Nút Tải về** vẫn luôn tải xuống máy, không tự mở.
- **Ghi chú**: sửa ghi chú của file (đổi tên file thì tải lại file với tên mới).
- **Xoá** (file hoặc thư mục): chuyển vào **Thùng rác**, không mất hẳn. Hộp xác nhận nêu rõ bao nhiêu thư mục con và file bị ảnh hưởng.

## 6. Khôi phục từ Thùng rác
Menu **Thùng rác**. Người sửa được thư viện thấy thêm mục **Thư viện mẫu đã xoá** (khi đang chọn dự án), hoặc thấy luôn trong bảng chung khi không chọn dự án.
- Thùng rác chỉ liệt kê **thư mục gốc của lần xoá** và file xoá riêng lẻ. **Khôi phục thư mục thì lấy lại luôn mọi thư mục con và file** đã bị xoá cùng lần đó.
- Thư mục cha còn nằm trong Thùng rác: hệ thống báo "Hãy khôi phục thư mục cha trước".
- Chỗ cũ đã có thư mục khác trùng tên: hệ thống báo rõ; đổi tên hoặc xoá thư mục đang trùng rồi khôi phục lại.

## 7. Khi hai người cùng sửa
Hai người cùng đổi tên một thư mục: người lưu sau nhận thông báo "Người khác vừa sửa, hãy tải lại" và không mất dữ liệu.

## 8. Việc thường gặp
| Tình huống | Cách làm |
|---|---|
| Không thấy mục "Thư viện mẫu" | Bạn chưa có vai trò nào và không thuộc phòng CCM. Nhờ quản trị viên gán vai trò ở một dự án hoặc đưa vào phòng CCM |
| Thấy thư viện nhưng không có nút tải lên | Bạn chỉ có quyền xem. Nhờ quản trị viên, Phòng dự thầu hoặc phòng CCM tải giúp |
| "Loại tệp này không được nhận" | Xem danh sách loại nhận ở mục 4; file đổi đuôi hoặc hỏng cũng bị từ chối |
| Cần thêm file dung lượng lớn hơn 50 MB | Nén hoặc tách file |

## 9. Dành cho quản trị và lập trình viên
- Quyền: `library.view`, `library.edit` trong `backend/permissions.py` (cờ `anywhere_roles`, `ccm_members`, `any_role` của `Permission`).
- Bảng `library_folders`, `library_files` (migration `0013`; 8 thư mục gốc tạo trong migration). File lưu trong thư mục `CCM_FILES_DIR` (mặc định `data\files`) với tên ngẫu nhiên; **sao lưu thư mục này cùng cơ sở dữ liệu** (xem hướng dẫn 3).
- Dịch vụ `backend/services/library.py`, đường dẫn `backend/routes/library.py`, trang `frontend/static/js/pages/library.js`.
- Thêm loại file nhận riêng cho thư viện: sửa `EXTRA_EXT` ở `library.py` và `CONTENT_TYPES`/`detect_type` ở `services/files.py`; R10 chung không đổi.
- Test: `tests/test_012_library.py` (TC1–TC12).
