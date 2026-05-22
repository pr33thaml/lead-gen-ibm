const $ = (id) => document.getElementById(id);

const PRESETS = {
  balanced: { geo_fit: 0.25, ai_fit: 0.25, marketing_fit: 0.25, sponsorship_fit: 0.25 },
  market: { geo_fit: 0.4, ai_fit: 0.15, marketing_fit: 0.3, sponsorship_fit: 0.15 },
  ai: { geo_fit: 0.15, ai_fit: 0.4, marketing_fit: 0.35, sponsorship_fit: 0.1 },
  events: { geo_fit: 0.2, ai_fit: 0.1, marketing_fit: 0.25, sponsorship_fit: 0.45 },
};

let clusters = [];
let currentRun = null;
let reviews = {};
let shortlist = new Set();
let aiShortlist = [];
let activeFilter = "all";
let selectedCompany = null;

function setStatus(mode, text, meta = "") {
  const bar = $("status-bar");
  bar.className = `status-bar ${mode || "idle"}`;
  $("status-text").textContent = text;
  $("status-meta").textContent = meta;
}

function showToast(msg, isError = false) {
  const t = $("toast");
  t.hidden = false;
  t.textContent = msg;
  t.className = isError ? "toast toast-err" : "toast toast-ok";
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => {
    t.hidden = true;
  }, 6000);
}

function esc(s) {
  const d = document.createElement("div");
  d.textContent = s ?? "";
  return d.innerHTML;
}

async function parseResponse(res) {
  const text = await res.text();
  let data = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    let detail = data.detail;
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg || d).join(", ");
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return data;
}

function tierClass(t) {
  return `tier-${(t || "d").toLowerCase()}`;
}

function renderFitCell(lead) {
  const points = (lead.fit_points || []).map((p) => `<li>${esc(p)}</li>`).join("");
  return `
    <div class="fit-cell">
      <div class="fit-head">${esc(lead.fit_headline || lead.tier_label || "")}</div>
      <ul>${points}</ul>
    </div>`;
}

function passesFilter(lead) {
  const rev = reviews[lead.company]?.verdict || "";
  if (activeFilter === "all") return true;
  if (activeFilter === "pending") return !rev;
  if (activeFilter === "approve") return rev === "approve";
  if (activeFilter === "reject") return rev === "reject";
  if (activeFilter === "tier-ab") return lead.tier === "A" || lead.tier === "B";
  return true;
}

function plainScoreSummary(lead) {
  const top = [...(lead.signals || [])].sort(
    (a, b) => (b.blended_score ?? 0) - (a.blended_score ?? 0)
  )[0];
  const weak = [...(lead.signals || [])].sort(
    (a, b) => (a.blended_score ?? 0) - (b.blended_score ?? 0)
  )[0];
  if (!top) return lead.tier_label || "Review fit in table.";
  return `${lead.tier_label || "Candidate"}: best on ${top.label.toLowerCase()}, weakest on ${weak?.label?.toLowerCase() || "—"}.`;
}

function showDetail(lead) {
  if (!lead) return;
  $("detail-content").hidden = false;
  $("panel-hint").hidden = true;
  $("detail-title").textContent = lead.company;
  const tb = $("detail-tier");
  tb.textContent = lead.tier || "—";
  tb.className = `tier-badge ${tierClass(lead.tier)}`;

  $("detail-score-num").textContent = lead.score ?? "—";
  $("detail-summary").textContent = plainScoreSummary(lead);
  $("detail-meta").textContent = `Outperforms ${lead.percentile ?? 0}% of batch · Tier ${lead.tier || "—"}`;

  $("detail-glance").innerHTML = (lead.signals || [])
    .map((s) => {
      const v = s.blended_score ?? s.score ?? 0;
      return `
      <div class="glance-row">
        <span>${esc(s.label)}</span>
        <div class="glance-track"><div class="glance-fill" style="width:${v}%"></div></div>
        <span class="glance-val">${v}</span>
      </div>`;
    })
    .join("");

  $("detail-points").innerHTML = (lead.fit_points || []).map((p) => `<li>${esc(p)}</li>`).join("");

  const calcEl = $("detail-calc-example");
  if (calcEl) {
    const lines = (lead.signals || []).map(
      (s) =>
        `<div class="calc-line"><span>${esc(s.label)} ${s.blended_score} × ${s.weight_pct}%</span><span>${s.contribution}</span></div>`
    );
    lines.push(
      `<div class="calc-line total"><span>Composite score</span><span>${lead.score} / 100</span></div>`
    );
    calcEl.innerHTML = lines.join("");
  }

  $("detail-roles").textContent = (lead.suggested_roles || []).join(" · ") || "—";

  document.querySelectorAll("#detail-content details.explain-box").forEach((d) => {
    d.open = false;
  });
}

function renderShortlistPanels() {
  $("ai-sl-count").textContent = aiShortlist.length;
  $("my-sl-count").textContent = shortlist.size;
  $("ai-shortlist").innerHTML =
    aiShortlist.map((c) => `<li>${esc(c)}</li>`).join("") || "<li>—</li>";
  $("my-shortlist").innerHTML =
    [...shortlist].map((c) => `<li>${esc(c)}</li>`).join("") ||
    "<li>No accounts selected — approve rows or import system list</li>";

  const onlyAi = aiShortlist.filter((c) => !shortlist.has(c));
  const onlyMine = [...shortlist].filter((c) => !aiShortlist.includes(c));
  if (!shortlist.size && !aiShortlist.length) {
    $("sl-diff").textContent = "";
  } else if (onlyMine.length) {
    $("sl-diff").textContent = `${onlyMine.length} account(s) on marketer shortlist only (not in system recommendation).`;
  } else if (onlyAi.length) {
    $("sl-diff").textContent = `${onlyAi.length} system-recommended account(s) pending marketer approval.`;
  } else {
    $("sl-diff").textContent = "Marketer shortlist aligned with system recommendation.";
  }
}

function renderTable(leads, runId, manifest) {
  currentRun = { runId, manifest, leads };
  aiShortlist = manifest.ai_shortlist || leads.filter((l) => l.ai_recommendation).map((l) => l.company).slice(0, 15);

  const tbody = $("leads-body");
  const visible = leads.filter(passesFilter);

  if (!visible.length) {
    tbody.innerHTML = `<tr class="empty-row"><td colspan="5">No rows for this filter.</td></tr>`;
  } else {
    tbody.innerHTML = visible
      .map((r) => {
        const rev = reviews[r.company]?.verdict || "";
        const rowCls = [
          rev === "reject" ? "row-rejected" : "",
          selectedCompany === r.company ? "selected" : "",
        ].join(" ");
        return `
        <tr class="${rowCls}" data-company="${esc(r.company)}">
          <td class="narrow"><span class="tier-badge ${tierClass(r.tier)}">${esc(r.tier)}</span></td>
          <td>${esc(r.company)}</td>
          <td class="num">${r.score}</td>
          <td>${renderFitCell(r)}</td>
          <td class="narrow">
            <div class="decision-btns">
              <button type="button" data-v="approve" class="${rev === "approve" ? "on-approve" : ""}">Approve</button>
              <button type="button" data-v="maybe" class="${rev === "maybe" ? "on-maybe" : ""}">Hold</button>
              <button type="button" data-v="reject" class="${rev === "reject" ? "on-reject" : ""}">Reject</button>
            </div>
          </td>
        </tr>`;
      })
      .join("");
  }

  tbody.querySelectorAll("tr[data-company]").forEach((row) => {
    const company = row.dataset.company;
    const lead = leads.find((l) => l.company === company);

    row.addEventListener("click", (e) => {
      if (e.target.closest("button")) return;
      selectedCompany = company;
      tbody.querySelectorAll("tr").forEach((tr) => tr.classList.remove("selected"));
      row.classList.add("selected");
      showDetail(lead);
    });

    row.querySelectorAll("[data-v]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const v = btn.dataset.v;
        const next = reviews[company]?.verdict === v ? "" : v;
        applyReview(company, next, row);
      });
    });
  });

  $("filter-bar").hidden = false;
  $("csv-link").href = `/api/runs/${runId}/csv`;
  $("csv-link").hidden = false;
  $("save-shortlist").disabled = false;
  $("apply-ai-sl").disabled = !aiShortlist.length;
  $("trace-json").textContent = JSON.stringify(manifest, null, 2);
  renderShortlistPanels();

  setStatus(
    "ready",
    `Run ${manifest.run_id}`,
    `${leads.length} records · Formula: weighted 4-signal model`
  );

  const first = visible[0] || leads[0];
  if (first) showDetail(first);
}

async function applyReview(company, verdict, row) {
  reviews[company] = { verdict, note: reviews[company]?.note || "" };

  if (verdict === "approve") shortlist.add(company);
  else shortlist.delete(company);

  row.classList.toggle("row-rejected", verdict === "reject");
  row.querySelectorAll("[data-v]").forEach((b) => {
    b.classList.remove("on-approve", "on-reject", "on-maybe");
    if (b.dataset.v === verdict) b.classList.add(`on-${verdict}`);
  });

  renderShortlistPanels();
  if (!verdict || !currentRun) return;

  await fetch("/api/review", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      company,
      run_id: currentRun.runId,
      verdict,
      note: reviews[company].note,
      rating: verdict === "approve" ? 5 : verdict === "reject" ? 1 : 3,
      shortlisted: verdict === "approve",
    }),
  });
}

async function loadClusters() {
  clusters = await fetch("/api/clusters").then((r) => r.json());
  $("cluster").innerHTML = clusters
    .map((c) => `<option value="${c.id}">${esc(c.name)} — ${esc(c.geo)}</option>`)
    .join("");
}

async function loadLatest() {
  const data = await fetch("/api/latest").then((r) => r.json());
  if (!data.has_run) return;

  $("cluster").value = data.cluster?.id || $("cluster").value;
  $("human-context").value = data.human_context || "";
  aiShortlist = data.ai_shortlist || [];

  (data.reviews || []).forEach((r) => {
    reviews[r.company] = { verdict: r.verdict || "", note: r.note || "" };
    if (r.verdict === "approve" || r.shortlisted) shortlist.add(r.company);
  });
  (data.shortlist || []).forEach((c) => shortlist.add(c));

  renderTable(data.scored, data.run_id, data.manifest);
}

document.querySelectorAll(".filter-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".filter-chip").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
    activeFilter = chip.dataset.filter;
    if (currentRun) renderTable(currentRun.leads, currentRun.runId, currentRun.manifest);
  });
});

$("run-btn").addEventListener("click", async () => {
  const btn = $("run-btn");
  btn.disabled = true;
  setStatus("", "Pipeline running…", "Discover → score → export");
  reviews = {};
  shortlist = new Set();

  try {
    const res = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cluster_id: $("cluster").value,
        human_context: $("human-context").value.trim(),
        weight_overrides: PRESETS[$("scoring-preset").value],
      }),
    });
    const data = await parseResponse(res);
    aiShortlist = data.ai_shortlist || [];
    renderTable(data.leads, data.manifest.run_id, data.manifest);
    showToast(`Pipeline complete — ${data.count} companies loaded`);
  } catch (e) {
    setStatus("idle", "Pipeline failed.", String(e.message || e));
    showToast(`Pipeline failed: ${e.message || "unknown error"}`, true);
  }
  btn.disabled = false;
});

$("apply-ai-sl").addEventListener("click", () => {
  aiShortlist.forEach((c) => {
    shortlist.add(c);
    reviews[c] = { verdict: "approve", note: "Imported from system recommendation" };
  });
  if (currentRun) renderTable(currentRun.leads, currentRun.runId, currentRun.manifest);
});

$("save-shortlist").addEventListener("click", async () => {
  if (!currentRun) {
    showToast("Run pipeline first", true);
    return;
  }
  if (!shortlist.size) {
    showToast("Shortlist empty — approve target accounts or import system list", true);
    return;
  }
  try {
    const res = await fetch("/api/shortlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ run_id: currentRun.runId, companies: [...shortlist] }),
    });
    const data = await parseResponse(res);
    const dl = $("crm-download");
    dl.href = data.download_url;
    dl.hidden = false;
    dl.textContent = `Download CRM file (${data.count})`;
    setStatus("ready", "Shortlist saved for CRM", `${data.count} companies · ${data.crm_file}`);
    showToast(`Shortlist saved (${data.count} accounts). Download CRM export below.`);
  } catch (e) {
    showToast(`Save failed: ${e.message}`, true);
  }
});

loadClusters().then(loadLatest);
