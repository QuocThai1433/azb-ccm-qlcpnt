// Trang đăng ký tài khoản (công khai). Gửi yêu cầu rồi chờ Quản trị viên duyệt (spec 009).
// Máy chủ cố ý trả cùng một câu "đã gửi" dù email đã có tài khoản hay chưa, nên trang không nói gì về việc đó.
import { api, ApiError } from "../api.js";
import { h } from "../dom.js";
import { t } from "../texts.js";
import { showFieldErrors } from "../ui/dialogs.js";
import { initSelects } from "../ui/select.js";

const form = document.getElementById("reg-form");
const done = document.getElementById("reg-done");
const errorBox = document.getElementById("reg-error");
const submit = form.querySelector("button[type=submit]");
const fullName = form.querySelector("[name=full_name]");
const email = form.querySelector("[name=email]");
const password = form.querySelector("[name=password]");
const confirm2 = form.querySelector("[name=password_confirm]");
let department = null;   // ô chọn phòng ban, dựng sau khi tải danh sách

function showError(text) {
  errorBox.hidden = !text;
  errorBox.replaceChildren(text ? document.createTextNode(text) : "");
}

function showDone(message) {
  form.hidden = true;
  document.getElementById("reg-lead").hidden = true;
  document.getElementById("reg-done-msg").textContent = message || t("register.doneMsg");
  done.hidden = false;
}

async function start() {
  try {
    const options = await api.get("/auth/register/options");
    document.getElementById("reg-email-hint").textContent = t("register.emailHint", { domain: options.domain });
    email.placeholder = `ten@${options.domain}`;
    document.getElementById("reg-rules").textContent = t("register.rules", { min: options.password_min_length });
    department = h("select", { name: "department_id" },
      h("option", { value: "" }, t("register.departmentPick")),
      ...options.departments.map((d) => h("option", { value: String(d.id) }, d.name)));
    document.getElementById("reg-dept-slot").replaceChildren(
      h("label", { class: "cb-field" }, h("span", {}, t("register.department")), department));
    initSelects();
  } catch (error) {
    form.hidden = true;
    showError(error instanceof ApiError && error.status === 404 ? t("register.disabled") : t("register.loadFail"));
    errorBox.after(h("a", { class: "cb-btn", href: "/login.html" }, t("register.backToLogin")));
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");
  const problems = {};
  if (!fullName.value.trim()) problems.full_name = t("register.needName");
  if (!email.value.trim()) problems.email = t("register.needEmail");
  if (!department?.value) problems.department_id = t("register.needDepartment");
  if (!password.value) problems.password = t("register.needPassword");
  else if (password.value !== confirm2.value) problems.password_confirm = t("register.mismatch");
  if (showFieldErrors(form, problems)) return;

  submit.disabled = true;
  submit.textContent = t("register.submitting");
  try {
    const result = await api.post("/auth/register", {
      full_name: fullName.value, email: email.value, department_id: Number(department.value),
      password: password.value, password_confirm: confirm2.value,
    }, { expect401: true });
    password.value = "";
    confirm2.value = "";
    showDone(result.message);
  } catch (error) {
    if (error instanceof ApiError) {
      const shown = showFieldErrors(form, error.fields);
      showError(shown ? "" : error.display);
    } else {
      showError(t("common.unknownError"));
    }
    submit.disabled = false;
    submit.textContent = t("register.submit");
  }
});

start();
