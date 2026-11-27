// B6: điều chỉnh kế hoạch chi tiết (spec 008). Dùng lại màn hình B2 (cùng phiên bản kế hoạch), chỉ khác tiêu đề.
import { render as renderB2 } from "./b2.js";

export const render = (ctx) => renderB2({ ...ctx, b6: true });
