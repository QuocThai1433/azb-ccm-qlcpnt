// Việc chờ tôi: các phiếu cần người dùng duyệt, kiểm tra hoặc giải trình. Bấm "Xử lý" đi thẳng tới chỗ làm.
import { api } from "../api.js";
import { h } from "../dom.js";
import { date, datetime, waited } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { pageHead } from "../ui/page.js";
import { dataTable } from "../ui/table.js";

export async function render() {
  const data = await api.get("/inbox");
  state.inboxCount = data.count;
  document.dispatchEvent(new CustomEvent("ccm:inbox-count"));
  return h(
    "section", { class: "stack" },
    pageHead(t("inbox.title"), t("inbox.titleEm"), t("inbox.lead")),
    dataTable({
      caption: t("nav.inbox"),
      stickyFirst: true,
      columns: [
        { key: "title", label: t("inbox.colTask"), render: (i) => h("span", { class: "cell-title" }, i.title) },
        { key: "project_code", label: t("inbox.colProject"), render: (i) => i.project_code || "–" },
        { key: "from_name", label: t("inbox.colFrom"), render: (i) => i.from_name || "–" },
        { key: "since", label: t("inbox.colWaiting"), render: (i) => h("span", { title: datetime(i.since) }, waited(i.since), h("span", { class: "cell-sub" }, ` · ${date(i.since)}`)) },
        { key: "link", label: "", render: (i) => h("a", { class: "cb-btn sm primary", href: i.link }, t("inbox.open")) },
      ],
      rows: data.items,
      empty: { title: t("inbox.empty"), hint: t("inbox.emptyHint"), iconName: "inbox" },
    }),
  );
}
