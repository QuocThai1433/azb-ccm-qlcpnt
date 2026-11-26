// Gọi API của máy chủ: tự gắn mã CSRF cho yêu cầu ghi, đọc lỗi tiếng Việt, báo khi phiên hết hạn.
import { t } from "./texts.js";
import { state } from "./state.js";

export class ApiError extends Error {
  constructor(status, body) {
    super(body?.message || t("common.unknownError"));
    this.status = status;
    this.code = body?.code || "";
    this.howToFix = body?.how_to_fix || "";
    this.fields = body?.fields || {};
  }
  /** Câu hiển thị cho người dùng: lỗi + cách sửa. */
  get display() {
    return this.howToFix ? `${this.message} ${this.howToFix}` : this.message;
  }
}

async function request(method, path, { params, body, expect401 = false } = {}) {
  const url = new URL(`/api${path}`, window.location.origin);
  for (const [key, value] of Object.entries(params || {})) {
    if (value !== null && value !== undefined && value !== "") url.searchParams.set(key, value);
  }
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET" && state.csrf) headers["X-CSRF-Token"] = state.csrf;

  let response;
  try {
    response = await fetch(url, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), credentials: "same-origin" });
  } catch {
    throw new ApiError(0, { code: "network", message: t("common.networkError") });
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    // 401 ở mọi nơi trừ lúc đăng nhập nghĩa là phiên hết hạn: báo cho khung hiện hộp thoại, giữ nguyên nội dung đang gõ.
    if (response.status === 401 && !expect401) window.dispatchEvent(new CustomEvent("ccm:session-expired"));
    throw new ApiError(response.status, data);
  }
  return data;
}

export const api = {
  get: (path, params, options) => request("GET", path, { params, ...options }),
  post: (path, body = {}, options) => request("POST", path, { body, ...options }),
  patch: (path, body = {}, options) => request("PATCH", path, { body, ...options }),
};
