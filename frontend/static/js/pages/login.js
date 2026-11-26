// Trang đăng nhập. Mọi lỗi đăng nhập cùng một câu (máy chủ cố ý không lộ email có tồn tại hay không).
import { api, ApiError } from "../api.js";
import { h } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { showFieldErrors } from "../ui/dialogs.js";

const form = document.getElementById("login-form");
const email = form.querySelector("[name=email]");
const password = form.querySelector("[name=password]");
const submit = form.querySelector("button[type=submit]");
const errorBox = document.getElementById("login-error");

function nextTarget() {
  const next = new URLSearchParams(window.location.search).get("next") || "";
  // Chỉ chấp nhận đường dẫn nội bộ dạng /abc (không "//host", không "/api/"), không cho chuyển ra trang ngoài.
  return /^\/(?![/\\])/.test(next) && !next.startsWith("/api/") ? next : "/";
}

function showError(text) {
  errorBox.hidden = !text;
  errorBox.replaceChildren(text ? document.createTextNode(text) : "");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");
  const problems = {};
  if (!email.value.trim()) problems.email = t("login.needEmail");
  if (!password.value) problems.password = t("login.needPassword");
  if (showFieldErrors(form, problems)) return;

  submit.disabled = true;
  submit.textContent = t("login.submitting");
  try {
    const result = await api.post("/auth/login", { email: email.value, password: password.value }, { expect401: true });
    state.csrf = result.csrf_token;
    window.location.replace(result.user.must_change_password ? "/change-password.html" : nextTarget());
  } catch (error) {
    showError(error instanceof ApiError ? error.display : t("common.unknownError"));
    password.value = "";
    password.focus();
    submit.disabled = false;
    submit.textContent = t("login.submit");
  }
});

// Hiện dòng "Đăng ký" chỉ khi máy chủ đang bật tự đăng ký; lỗi thì cứ ẩn, đăng nhập vẫn dùng bình thường.
api.get("/auth/register/options").then((o) => { document.getElementById("login-register").hidden = !o.enabled; }).catch(() => {});

void h;
