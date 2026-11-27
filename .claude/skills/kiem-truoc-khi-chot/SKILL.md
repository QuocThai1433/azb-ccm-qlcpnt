---
name: kiem-truoc-khi-chot
description: Quy trình làm kỹ cho CCM - tra skill có sẵn, liệt kê mọi trường hợp (vai trò, trạng thái, nguồn dữ liệu, dữ liệu biên), kiểm thật trên app, rồi mới chốt và merge. Dùng khi sửa mã nghiệp vụ, giao diện, dữ liệu mẫu, tài liệu, hoặc khi lão đại dặn "làm kỹ", "kiểm mọi trường hợp", "tự kiểm tra rồi mới chốt".
---

# Kiểm trước khi chốt (CCM)

Đi theo thứ tự, mỗi bước ghi một dòng kết quả vào báo cáo cuối. Quy tắc cứng: `.claude/rules/lam-ky-truoc-khi-chot.md`.

## Bước 1. Hiểu việc và tra skill
- Nói lại việc bằng một câu. Yêu cầu mơ hồ có nhiều hướng thì dùng skill `hoi-nguoc-lam-ro`.
- Rà skill có sẵn (`.claude/skills/`, plugin, `SearchSkills`). Chọn skill khớp, nói một dòng đã dùng skill nào. Gợi ý theo loại việc:
  - Giao diện: cổng `.claude/rules/truoc-khi-code-giao-dien.md`, `ui-controls`, `mobile-check`, `frontend-design`.
  - Chữ nút, thông báo: `design:ux-copy`.
  - Thử trên trình duyệt: trình duyệt trong app (`mcp__Claude_Browser__*`) hoặc `playwright-cli`.
  - Cuối việc: `commit-merge`.
- Việc sẽ lặp lại mà chưa có skill: tạo `.claude/skills/<tên>/SKILL.md`, ghi vào bảng skill ở `CLAUDE.md`.

## Bước 2. Bảng trường hợp
Viết bảng (trong đầu hoặc trong báo cáo) cho các trục: vai trò · trạng thái dự án và phiên bản · **nguồn gốc dữ liệu** (Rev từ B1 hay B5, kế hoạch v1 hay v2+, kỳ chốt hay mở) · dữ liệu biên (trống, 0, âm, ngày tương lai) · thứ tự thao tác (bị trả về, xung đột, phiên hết hạn) · giao diện (sáng/tối, 375px, rỗng, lỗi).
Mỗi ô khả dĩ phải có test hoặc lần thử thật. Ô không thể thử thì ghi vào "chưa kiểm".

## Bước 3. Làm theo spec và tài liệu
Hành vi đổi thì sửa `specs/` trước và ghi `docs/quyet-dinh.md` kèm ngày. Thêm bảng hoặc cột phải qua migration (`.claude/rules/co-so-du-lieu.md`).

## Bước 4. Kiểm
1. `scripts\test.bat` xanh; mỗi lỗi mới tìm thấy thêm một test.
2. Chạy app ở cổng khác 8100 trên CSDL của worktree, thao tác thật theo từng vai, đọc lại màn hình. Dữ liệu thử chỉ nạp vào CSDL thật khi lão đại nói rõ.
3. Giao diện: sáng/tối và 375px (không tràn ngang).
4. Đọc lại diff; sửa tài liệu và hướng dẫn tập huấn cùng commit.

## Bước 5. Việc không đảo ngược
Duyệt cuối, chốt kỳ, đóng dự án, xoá: **hỏi lão đại trước**. Bị hệ thống chặn thì dừng và báo.

## Bước 6. Dọn và báo
Tắt server thử, chuyển tài khoản/dự án mẫu vào Thùng rác, rồi `commit-merge`. Báo cáo: đã làm gì · đã kiểm gì · **chưa kiểm gì** · còn dọn gì.
