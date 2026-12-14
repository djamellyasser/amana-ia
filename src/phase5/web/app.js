"use strict";

const $ = (id) => document.getElementById(id);
const original = $("original");
const checkedRows = new Set();
let state;
let busy = false;
let editing;
let editSelection;

function selection() {
  const start = original.selectionStart;
  const end = original.selectionEnd;
  return { start, end, text: original.value.slice(start, end) };
}

function controls() {
  for (const element of document.querySelectorAll("main button, header button, main select, main input")) {
    element.disabled = busy || !state;
  }
  if (busy || !state) return;
  $("analyze").disabled = !state.can_analyze;
  $("add").disabled = !state.text;
  $("evaluate").disabled = !state.text || state.preview === null;
  $("confirm").disabled = !state.text || state.preview === null || state.approved;
  $("approve").disabled = $("confirm").disabled || !$("confirm").checked;
  $("download").disabled = !state.approved;
  $("link").disabled = checkedRows.size < 2;
  $("unlink").disabled = checkedRows.size === 0;
}

function rowButton(label, handler) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.addEventListener("click", handler);
  return button;
}

function fillLabels(select, labels) {
  const saved = select.value || "CARD_NUMBER";
  select.replaceChildren(...labels.map((label) => new Option(label, label)));
  select.value = saved;
}

function render(next) {
  if (next.revision === state?.revision) return;
  if (!state) {
    fillLabels($("label"), next.labels);
    fillLabels($("edit-label"), next.labels);
  }
  if (next.text !== state?.text) original.value = next.text;
  state = next;
  checkedRows.clear();
  $("source").textContent = state.source || "Load the fictional demo or enter local text.";
  $("policy").value = state.policy;
  $("preview").textContent = state.preview ?? state.problem;
  $("unmasked").hidden = !state.unmasked;
  $("badge").textContent = state.approved ? "Approved" : "Awaiting approval";
  $("badge").classList.toggle("approved", state.approved);
  $("confirm").checked = false;
  $("comparison").hidden = true;
  $("empty").hidden = state.spans.length > 0;
  $("spans").replaceChildren();

  for (const [index, span] of state.spans.entries()) {
    const row = $("spans").insertRow();
    const check = document.createElement("input");
    check.type = "checkbox";
    check.setAttribute("aria-label", `Select span ${index + 1}`);
    check.addEventListener("change", () => {
      if (check.checked) checkedRows.add(index);
      else checkedRows.delete(index);
      controls();
    });
    row.insertCell().append(check);
    const quote = row.insertCell();
    quote.dir = "auto";
    quote.className = "span-text";
    quote.textContent = span.text;
    for (const value of [span.label, `${span.start}–${span.end}`, span.group ?? "—", span.masked ? "Mask" : "Keep"]) {
      row.insertCell().textContent = value;
    }
    const actions = row.insertCell();
    actions.append(
      rowButton("Edit", () => openEdit(index, span)),
      rowButton("Remove", () => request("remove", { index })),
    );
  }
}

async function request(action, args = {}) {
  if (busy) return;
  busy = true;
  controls();
  $("notice").textContent = {
    demo: "Loading cached fictional fixture predictions…",
    analyze: "Analyzing document locally…",
  }[action] || "";
  try {
    const response = await fetch("/review", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-AmanAI-Review": "1" },
      body: JSON.stringify({ action, revision: state?.revision, ...args }),
    });
    if (action === "export" && response.ok) {
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = "protected.txt";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } else {
      const result = await response.json();
      if (!response.ok) {
        if (result.state) render(result.state);
        throw new Error(result.error);
      }
      if (action === "evaluate") showComparison(result);
      else render(result);
    }
    $("notice").textContent = state.problem || (action === "demo"
      ? "The illustrative fixture predictions omit a card. Select its full number in the original and add it as CARD_NUMBER."
      : "");
  } catch (error) {
    $("notice").textContent = error.message;
  } finally {
    busy = false;
    controls();
  }
}

function showComparison(result) {
  for (const side of ["before", "after"]) {
    const entries = result[side].map(({ label, text, count }) => {
      const item = document.createElement("li");
      const value = document.createElement("bdi");
      value.textContent = text;
      item.append(label, " · ", value, ` × ${count}`);
      return item;
    });
    if (!entries.length) {
      const item = document.createElement("li");
      item.textContent = "No monetary fields detected.";
      entries.push(item);
    }
    $(side).replaceChildren(...entries);
  }
  $("comparison").hidden = false;
}

function openEdit(index, span) {
  editing = index;
  editSelection = selection();
  $("edit-label").value = span.label;
  $("edit-text").textContent = span.text;
  $("use-selection").checked = false;
  $("use-selection").disabled = editSelection.start === editSelection.end;
  $("edit-dialog").showModal();
}

$("edit-dialog").addEventListener("close", () => {
  if ($("edit-dialog").returnValue !== "save") return;
  const args = { index: editing, label: $("edit-label").value };
  if ($("use-selection").checked) args.selection = editSelection;
  request("edit", args);
});
$("document").onclick = () => {
  $("new-text").value = state.text;
  $("document-dialog").showModal();
};
$("document-dialog").addEventListener("close", () => {
  if ($("document-dialog").returnValue === "save") {
    request("document", { text: $("new-text").value });
  }
});
for (const id of ["document-dialog", "edit-dialog"]) {
  $(id).addEventListener("cancel", () => { $(id).returnValue = "cancel"; });
}

$("demo").onclick = () => request("demo");
$("analyze").onclick = () => request("analyze");
$("policy").onchange = () => request("policy", { policy: $("policy").value });
$("add").onclick = () => request("add", { selection: selection(), label: $("label").value });
$("link").onclick = () => request("link", { indices: [...checkedRows] });
$("unlink").onclick = () => request("unlink", { indices: [...checkedRows] });
$("evaluate").onclick = () => request("evaluate");
$("confirm").onchange = controls;
$("approve").onclick = () => request("approve", { confirmed: $("confirm").checked });
$("download").onclick = () => request("export");
request("state");
