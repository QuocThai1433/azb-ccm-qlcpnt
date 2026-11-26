// Trang đổi mật khẩu (cũng là trang bắt buộc khi người dùng đang dùng mật khẩu tạm).
import { api, ApiError } from "../api.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { showFieldErrors } from "../ui/dialogs.js";

const form = document.getElementById("pw-form");
const current = form.querySelector("[name=current_password]");
const next = form.querySelector("[name=new_password]");
const confirm2 = form.querySelector("[name=confirm_password]");
const submit = form.querySelector("button[type=submit]");
const errorBox = document.getElementById("pw-error");
const lead = document.getElementById("pw-lead");

function showError(text) {
  errorBox.hidden = !text;
  errorBox.replaceChildren(text ? document.createTextNode(text) : "");
}

async function logout() {
  try { await api.post("/auth/logout"); } catch { /* đã hết phiên thì thôi */ }
  window.location.replace("/login.html");
}

async function start() {
  try {
    const me = await api.get("/auth/me", {}, { expect401: true });
    state.csrf = me.csrf_token;
    state.user = me.user;
    lead.textContent = me.user.must_change_password ? t("changePassword.forcedLead") : t("changePassword.lead");
    document.getElementById("pw-rules").textContent = t("changePassword.rules", { min: 10 });
  } catch (error) {
    window.location.replace("/login.html");   // chưa đăng nhập hoặc hết phiên
    return;
  }
  current.focus();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");
  const problems = {};
  if (!current.value) problems.current_password = t("common.required");
  if (!next.value) problems.new_password = t("common.required");
  else if (next.value !== confirm2.value) problems.confirm_password = t("changePassword.mismatch");
  if (showFieldErrors(form, problems)) return;

  submit.disabled = true;
  submit.textContent = t("changePassword.submitting");
  try {
    await api.post("/auth/change-password", { current_password: current.value, new_password: next.value });
    window.location.replace("/");   // phiên hiện tại giữ nguyên; các phiên khác đã bị thu hồi
  } catch (error) {
    if (error instanceof ApiError) {
      const shown = showFieldErrors(form, error.fields);
      showError(shown ? error.message : error.display);
    } else {
      showError(t("common.unknownError"));
    }
    submit.disabled = false;
    submit.textContent = t("changePassword.submit");
  }
});

document.getElementById("pw-logout").addEventListener("click", logout);
start();
