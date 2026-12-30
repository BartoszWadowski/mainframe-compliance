"use strict";
const byId = (id) => document.getElementById(id);
const data = JSON.parse(byId("snapshot").textContent);
const { controls, findings } = data;
const control = (id) => controls.find((c) => c.id === id);
const escapeText = (value) =>
  String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const open = (rows) => rows.filter((r) => r.status === "Open");
const distinct = (rows) => new Map(rows.map((r) => [r.subject, r]));
const remaining = open(findings);
const subjects = distinct(findings).size;
const pending = distinct(remaining).size;
const high = remaining.filter((r) => r.severity === "High").length;
const fmt = (date) =>
  new Date(date).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const badge = (s) =>
  '<span class="chip ' + s.toLowerCase() + '">' + escapeText(s) + "</span>";
function metric(label, value, context, num, den) {
  const pct = den ? Math.min(100, (100 * num) / den) : 0;
  return (
    '<div class="metric"><b>' +
    label +
    "</b><strong>" +
    value +
    "</strong><small>" +
    context +
    '</small><div class="track" aria-hidden="true"><div class="fill" style="width:' +
    pct +
    '%"></div></div></div>'
  );
}
const clock = (stamp) => stamp.slice(11, 16);
byId("stamp").textContent = fmt(data.as_of) + " · UTC";
byId("subtitle").textContent =
  fmt(data.start) +
  " " +
  clock(data.start) +
  " – " +
  fmt(data.handover) +
  " " +
  clock(data.handover) +
  " UTC · " +
  data.attempts +
  " runs · Retest " +
  clock(data.retest_at);
byId("metrics").innerHTML = [
  metric(
    "Jobs requiring follow-up",
    pending + " <em>of " + data.population + "</em>",
    subjects + " jobs flagged at handover",
    pending,
    data.population,
  ),
  metric(
    "Open findings",
    remaining.length + " <em>of " + findings.length + "</em>",
    "After the " + clock(data.retest_at) + " retest",
    remaining.length,
    findings.length,
  ),
  metric(
    "High severity",
    high + " <em>open</em>",
    "Across " +
      distinct(remaining.filter((r) => r.severity === "High")).size +
      " jobs",
    high,
    remaining.length,
  ),
  metric(
    "Closed at retest",
    findings.length - remaining.length,
    "Evidence gaps resolved",
    findings.length - remaining.length,
    findings.length,
  ),
].join("");
const displayValue = (f) => escapeText(f.time);
const exportValue = (f) => f.time;
const subtotal = (rows) =>
  "<span>Distinct jobs in view · " +
  distinct(rows).size +
  "</span><strong>" +
  open(rows).length +
  " open findings</strong>";
const caseSummary = (rows) =>
  open(rows).length
    ? "Job follow-up · " +
      open(rows).length +
      " open of " +
      rows.length +
      " flagged"
    : "All findings for this job closed";
const timeline = (f) =>
  "<h3>Job timeline · UTC</h3>" +
  f.events
    .map(
      (e) =>
        '<div class="event"><time>' +
        escapeText(e.time) +
        "</time><span>" +
        escapeText(e.text) +
        "</span></div>",
    )
    .join("");

const queue = byId("lines"),
  aside = byId("detail");
const search = byId("query"),
  rule = byId("rule");
const statusButtons = Array.from(byId("status").children);
let current = "MF01-J04010";
let selection = [],
  status = "All";
for (const c of controls) rule.add(new Option(c.id + " · " + c.name, c.id));

function row(f) {
  const name = control(f.control).name;
  return (
    '<tr class="' +
    (current === f.id ? "active" : "") +
    '"><td><strong>' +
    escapeText(f.subject) +
    "</strong><small>" +
    escapeText(f.label) +
    "</small></td>" +
    '<td><button type="button" aria-pressed="' +
    (current === f.id) +
    '" aria-label="' +
    escapeText(f.subject + " " + name) +
    '">' +
    escapeText(name) +
    "</button><small>" +
    escapeText(f.control) +
    " · " +
    escapeText(f.severity) +
    "</small></td>" +
    '<td class="amount">' +
    displayValue(f) +
    "</td><td>" +
    badge(f.status) +
    "</td></tr>"
  );
}
function showDetail() {
  const f = selection.find((r) => r.id === current);
  if (!f) {
    aside.innerHTML = "<p>Select a finding to inspect its evidence.</p>";
    return;
  }
  const c = control(f.control);
  const related = findings.filter((r) => r.subject === f.subject);
  const peers = related.filter((r) => r.id !== f.id);
  aside.innerHTML =
    '<div class="detailtop"><span class="ident">' +
    escapeText(f.id) +
    "</span>" +
    badge(f.status) +
    "</div>" +
    "<h2>" +
    escapeText(c.name) +
    "</h2><p>" +
    escapeText(f.subject) +
    " · " +
    escapeText(f.label) +
    " · " +
    displayValue(f) +
    " UTC</p>" +
    '<div class="box"><h3>Shift handover · 06:00</h3><p>' +
    escapeText(f.evidence) +
    "</p></div>" +
    "<h3>Retest · 08:00</h3><p>" +
    escapeText(f.retest) +
    "</p>" +
    "<h3>" +
    escapeText(c.owner) +
    " · " +
    (f.status === "Closed" ? "Closure criteria" : "Follow-up") +
    "</h3><p>" +
    escapeText(f.status === "Closed" ? c.proof : f.action) +
    "</p>" +
    "<hr><p><strong>" +
    caseSummary(related) +
    "</strong></p>" +
    (peers.length
      ? '<div class="related">Also flagged' +
        peers
          .map(
            (s, i) =>
              '<button class="link" data-peer="' +
              i +
              '">' +
              escapeText(s.control) +
              " · " +
              s.status +
              "</button>",
          )
          .join("") +
        "</div>"
      : "") +
    timeline(f) +
    '<button id="back" class="link">↑ Back to findings</button>';
  aside.querySelectorAll("[data-peer]").forEach(
    (b) =>
      (b.onclick = () => {
        const peer = peers[Number(b.dataset.peer)];
        if (!selection.includes(peer)) {
          status = "All";
          search.value = f.subject;
          rule.value = "";
        }
        current = peer.id;
        render();
        aside.focus({ preventScroll: true });
        if (innerWidth <= 950) aside.scrollIntoView();
      }),
  );
  byId("back").onclick = () => {
    byId("work").scrollIntoView();
    search.focus({ preventScroll: true });
  };
}
function activate(f) {
  current = f.id;
  Array.from(queue.children).forEach((tr, i) => {
    tr.classList.toggle("active", selection[i].id === current);
    tr.querySelector("button").setAttribute(
      "aria-pressed",
      selection[i].id === current,
    );
  });
  showDetail();
  if (innerWidth <= 950) {
    aside.scrollIntoView();
    aside.focus({ preventScroll: true });
  }
}
function render() {
  const term = search.value.trim().toLowerCase();
  for (const b of statusButtons)
    b.setAttribute("aria-pressed", String(b.textContent === status));
  selection = findings.filter((f) => {
    const c = control(f.control);
    const corpus = [
      f.subject,
      f.control,
      f.id,
      f.label,
      c.name,
      c.owner,
      f.evidence,
      f.retest,
      f.action,
      f.severity,
      ...(f.events || []).map((e) => e.text),
    ].join(" ");
    return (
      (!rule.value || rule.value === c.id) &&
      (status === "All" ||
        status === f.status ||
        (status === "High severity" && f.severity === "High")) &&
      corpus.toLowerCase().includes(term)
    );
  });
  if (!selection.some((f) => f.id === current)) current = selection[0]?.id;
  byId("count").textContent =
    selection.length + " of " + findings.length + " findings";
  byId("empty").hidden = selection.length > 0;
  byId("export").disabled = !selection.length;
  queue.innerHTML = selection.map(row).join("");
  Array.from(queue.children).forEach(
    (tr, i) => (tr.onclick = () => activate(selection[i])),
  );
  byId("subtotal").innerHTML = subtotal(selection);
  showDetail();
}
function reset(filter = "") {
  rule.value = filter;
  search.value = "";
  status = "All";
  current = null;
  render();
}
byId("clear").onclick = () => reset();
for (const b of statusButtons)
  b.onclick = () => {
    status = b.textContent;
    render();
  };
search.oninput = render;
rule.onchange = render;
const matrix = byId("matrix");
function switchView(useMatrix, brief = false) {
  byId("brief").hidden = !brief;
  byId("briefTab").setAttribute("aria-pressed", String(brief));
  byId("work").hidden = useMatrix || brief;
  matrix.hidden = !useMatrix;
  byId("export").hidden = useMatrix || brief;
  byId("casesTab").setAttribute("aria-pressed", String(!useMatrix && !brief));
  byId("controlsTab").setAttribute("aria-pressed", String(useMatrix));
}
byId("briefTab").onclick = () => switchView(false, true);
byId("brief")
  .querySelectorAll("[data-find]")
  .forEach(
    (b) =>
      (b.onclick = () => {
        switchView(false);
        status = "All";
        rule.value = "";
        current = null;
        search.value = b.dataset.find;
        render();
        byId("casesTab").scrollIntoView();
        byId("casesTab").focus({ preventScroll: true });
      }),
  );
byId("casesTab").onclick = () => switchView(false);
byId("controlsTab").onclick = () => switchView(true);
matrix.innerHTML = controls
  .map((c) => {
    const matches = findings.filter((f) => f.control === c.id);
    const tested = data.tested?.[c.id] ?? data.population;
    return (
      '<article class="panel rulecard"><div class="cardhead"><span class="ident">' +
      escapeText(c.id) +
      "</span><small>" +
      tested +
      " checks · " +
      open(matches).length +
      " open after retest</small></div>" +
      "<h2>" +
      escapeText(c.name) +
      "</h2><p>" +
      escapeText(c.rule) +
      "</p><h3>Risk</h3><p>" +
      escapeText(c.risk) +
      "</p>" +
      "<h3>Evidence · " +
      escapeText(c.owner) +
      "</h3><p>" +
      escapeText(c.proof) +
      '</p><button class="link">Review findings (' +
      matches.length +
      ") →</button></article>"
    );
  })
  .join("");
matrix.querySelectorAll("button").forEach(
  (b, i) =>
    (b.onclick = () => {
      switchView(false);
      reset(controls[i].id);
      byId("casesTab").focus();
    }),
);
function csvCell(value) {
  let s = String(value);
  if (/^[\s]*[=+@-]/.test(s)) s = "'" + s;
  return '"' + s.replaceAll('"', '""') + '"';
}
byId("export").onclick = () => {
  const rows = [
    [
      "finding_id",
      "control",
      "subject",
      "label",
      "time_utc",
      "severity",
      "owner",
      "status",
      "evidence",
      "action",
      "retest",
    ],
    ...selection.map((f) => [
      f.id,
      f.control,
      f.subject,
      f.label,
      exportValue(f),
      f.severity,
      control(f.control).owner,
      f.status,
      f.evidence,
      f.action,
      f.retest,
    ]),
  ];
  const file = new Blob(
    ["\ufeff" + rows.map((r) => r.map(csvCell).join(",")).join("\r\n")],
    { type: "text/csv;charset=utf-8" },
  );
  const a = document.createElement("a");
  a.href = URL.createObjectURL(file);
  a.download = "batch-findings-" + data.as_of + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
render();
