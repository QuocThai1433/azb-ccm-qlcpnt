// Giao diện sáng/tối. Nạp đồng bộ ở <head> mọi trang để đặt chủ đề trước khi vẽ (khỏi nháy trắng).
// Nhớ lựa chọn trong localStorage (có thể bị chặn: khi đó vẫn chạy, chỉ không nhớ). Mặc định: sáng.
(function () {
  var KEY = "ccm.theme";
  var root = document.documentElement;
  var buttons = [];

  function read() { try { return localStorage.getItem(KEY) === "dark" ? "dark" : "light"; } catch (e) { return "light"; } }
  function apply(mode) {
    root.setAttribute("data-theme", mode);
    buttons.forEach(paint);
  }
  var SUN = '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false"><circle cx="8" cy="8" r="3" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';
  var MOON = '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false"><path d="M13.2 9.6A5.6 5.6 0 016.4 2.8a5.6 5.6 0 106.8 6.8z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>';

  function paint(button) {
    var dark = root.getAttribute("data-theme") === "dark";
    button.innerHTML = (dark ? SUN : MOON) + '<span class="theme-text">' + (dark ? "Sáng" : "Tối") + "</span>";
    button.setAttribute("aria-label", dark ? "Chuyển sang giao diện sáng" : "Chuyển sang giao diện tối");
    button.setAttribute("aria-pressed", String(dark));
  }
  function toggle() {
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    try { localStorage.setItem(KEY, next); } catch (e) { /* không lưu được thì thôi */ }
    apply(next);
  }
  function makeButton(extraClass) {
    var button = document.createElement("button");
    button.type = "button";
    button.className = "theme-btn" + (extraClass ? " " + extraClass : "");
    button.addEventListener("click", toggle);
    buttons.push(button);
    paint(button);
    return button;
  }

  apply(read());
  window.ccmTheme = { toggle: toggle, makeButton: makeButton };

  // Trang không có thanh trên của app (đăng nhập, đăng ký, đổi mật khẩu): nút nổi ở góc phải.
  document.addEventListener("DOMContentLoaded", function () {
    if (!document.getElementById("topbar")) document.body.appendChild(makeButton("floating"));
  });
})();
