const els = {
  openCount: document.getElementById("open-count"),
  visibleCount: document.getElementById("visible-count"),
  filter: document.getElementById("project-filter"),
  filterLabel: document.querySelector("#project-filter .label"),
  menu: document.getElementById("project-menu"),
  toolbar: document.querySelector(".toolbar"),
  settledToggle: document.getElementById("settled-toggle"),
  grid: document.getElementById("grid"),
  boardStatus: document.getElementById("board-status"),
  fab: document.getElementById("fab"),
  editor: document.getElementById("editor"),
  editorTitle: document.getElementById("editor-title"),
  editorForm: document.getElementById("editor-form"),
  text: document.getElementById("issue-text"),
  textCount: document.getElementById("text-count"),
  project: document.getElementById("issue-project"),
  error: document.getElementById("editor-error"),
  deleteButton: document.getElementById("editor-delete"),
  confirm: document.getElementById("editor-confirm"),
  confirmCancel: document.getElementById("confirm-cancel"),
  confirmDelete: document.getElementById("confirm-delete"),
  foot: document.getElementById("editor-foot"),
  cancel: document.getElementById("editor-cancel"),
  close: document.getElementById("editor-close"),
  submit: document.getElementById("editor-submit"),
  template: document.getElementById("card-template"),
};

const state = {
  issues: [],
  projectsWithIssues: [],
  availableProjects: [],
  project: null,
  settled: false,
  editingId: null,
  confirmingDelete: false,
  refreshToken: 0,
};

const SVG_NS = "http://www.w3.org/2000/svg";
const LAST_PROJECT_KEY = "docket:lastProject";

function readUrl() {
  const params = new URLSearchParams(window.location.search);
  state.project = params.get("project") || null;
  state.settled = params.get("settled") === "1";
}

function writeUrl() {
  const params = new URLSearchParams();
  if (state.project) params.set("project", state.project);
  if (state.settled) params.set("settled", "1");
  const query = params.toString();
  window.history.replaceState(
    null,
    "",
    window.location.pathname + (query ? `?${query}` : ""),
  );
}

function totalOpen() {
  return state.projectsWithIssues.reduce((sum, project) => sum + project.open, 0);
}

function setVisibleCount(count) {
  els.visibleCount.textContent = String(count);
  els.visibleCount.setAttribute(
    "aria-label",
    `${count} ${count === 1 ? "issue" : "issues"} shown`,
  );
}

function readLastProject() {
  try {
    return window.localStorage.getItem(LAST_PROJECT_KEY);
  } catch {
    return null;
  }
}

function rememberProject(project) {
  try {
    window.localStorage.setItem(LAST_PROJECT_KEY, project);
  } catch {
    /* storage can be unavailable; the default is not essential */
  }
}

function icon(id, size = 16) {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("width", String(size));
  svg.setAttribute("height", String(size));
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(SVG_NS, "use");
  use.setAttribute("href", `#${id}`);
  svg.append(use);
  return svg;
}

function formatAge(iso) {
  const created = new Date(iso);
  const seconds = Math.max(0, (Date.now() - created.getTime()) / 1000);
  if (seconds < 60) return "just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  if (seconds < 7 * 86400) return `${Math.floor(seconds / 86400)}d ago`;
  if (seconds < 35 * 86400) return `${Math.floor(seconds / (7 * 86400))}w ago`;
  const options = { month: "short", day: "numeric" };
  if (created.getFullYear() !== new Date().getFullYear()) options.year = "numeric";
  return new Intl.DateTimeFormat("en-US", options).format(created);
}

function statusPanel(title, copy, { error = false } = {}) {
  els.boardStatus.className = `board-status empty${error ? " error" : ""}`;
  els.boardStatus.replaceChildren();
  const heading = document.createElement("span");
  heading.className = "t-title";
  heading.textContent = title;
  const body = document.createElement("span");
  body.className = "t-body muted";
  body.textContent = copy;
  els.boardStatus.append(heading, body);
  return els.boardStatus;
}

function renderBoard() {
  els.openCount.textContent = `${totalOpen()} open`;
  setVisibleCount(state.issues.length);
  els.filterLabel.textContent = state.project || "All projects";
  els.settledToggle.checked = state.settled;

  renderMenu();
  els.grid.replaceChildren();
  for (const issue of state.issues) {
    const card = els.template.content.firstElementChild.cloneNode(true);
    card.dataset.id = String(issue.id);
    if (issue.state === "settled") card.classList.add("is-settled");
    card.querySelector(".issue-id").textContent = `#${issue.id}`;
    card.querySelector(".card-text").textContent = issue.text;
    card.querySelector(".chip-project .label").textContent = issue.project;
    const time = card.querySelector(".time");
    time.textContent = formatAge(issue.created_at);
    time.dateTime = issue.created_at;
    time.title = new Date(issue.created_at).toLocaleString();
    const edit = card.querySelector(".icon-btn");
    const excerpt = issue.text.replace(/\s+/g, " ").slice(0, 60);
    edit.setAttribute("aria-label", `Edit issue: ${issue.project} — ${excerpt}`);
    edit.addEventListener("click", () => openEditor(issue));
    els.grid.append(card);
  }

  els.boardStatus.className = "board-status";
  els.boardStatus.replaceChildren();
  if (state.issues.length === 0) {
    const title = state.project
      ? state.settled
        ? `No issues for ${state.project}`
        : `No open issues for ${state.project}`
      : "No issues yet";
    const copy =
      state.project && !state.settled
        ? "Settled issues stay hidden until you turn on Show settled. Use + to add one."
        : "Use + to add one.";
    statusPanel(title, copy);
  }
}

function renderMenu() {
  els.menu.replaceChildren();
  const rows = [
    { name: "All projects", project: null, count: totalOpen() },
    ...state.projectsWithIssues.map((project) => ({
      name: project.name,
      project: project.name,
      count: project.open,
    })),
  ];
  rows.forEach((row, index) => {
    const option = document.createElement("div");
    option.className = "menu-row";
    option.id = `project-option-${index}`;
    option.dataset.project = row.project || "";
    option.setAttribute("role", "option");
    const selected = row.project === state.project;
    option.setAttribute("aria-selected", String(selected));
    if (selected) option.classList.add("selected");

    const name = document.createElement("span");
    name.className = "menu-name";
    name.textContent = row.name;
    const count = document.createElement("span");
    count.className = "count";
    count.textContent = String(row.count);
    const tick = icon("i-check");
    tick.setAttribute("class", "tick");

    option.append(name, count, tick);
    option.addEventListener("click", () => selectProject(row.project));
    els.menu.append(option);
  });
}

let activeIndex = 0;

function setActive(index) {
  const options = [...els.menu.querySelectorAll('[role="option"]')];
  if (options.length === 0) return;
  activeIndex = Math.max(0, Math.min(index, options.length - 1));
  options.forEach((option, i) => option.classList.toggle("active", i === activeIndex));
  els.menu.setAttribute("aria-activedescendant", options[activeIndex].id);
  options[activeIndex].scrollIntoView({ block: "nearest" });
}

function openMenu() {
  renderMenu();
  const options = [...els.menu.querySelectorAll('[role="option"]')];
  const selected = options.findIndex(
    (option) => option.getAttribute("aria-selected") === "true",
  );
  activeIndex = selected >= 0 ? selected : 0;
  els.menu.hidden = false;
  els.filter.setAttribute("aria-expanded", "true");
  setActive(activeIndex);
  els.menu.focus();
}

function closeMenu({ focusFilter = true } = {}) {
  if (els.menu.hidden) return;
  els.menu.hidden = true;
  els.filter.setAttribute("aria-expanded", "false");
  els.menu.removeAttribute("aria-activedescendant");
  if (focusFilter) els.filter.focus();
}

function selectProject(project) {
  state.project = project || null;
  writeUrl();
  closeMenu();
  refresh();
}

function showLoading() {
  if (state.issues.length > 0) return;
  els.boardStatus.className = "board-status loading";
  els.boardStatus.textContent = "Loading issues…";
}

async function refresh({ silent = false } = {}) {
  if (els.editor.open) return;
  const token = ++state.refreshToken;
  if (!silent) showLoading();
  try {
    const issueQuery = new URLSearchParams();
    issueQuery.set("state", state.settled ? "all" : "open");
    if (state.project) issueQuery.set("project", state.project);
    const [projectsResponse, issuesResponse] = await Promise.all([
      fetch("/api/projects", { cache: "no-store" }),
      fetch(`/api/issues?${issueQuery}`, { cache: "no-store" }),
    ]);
    if (!projectsResponse.ok || !issuesResponse.ok) {
      throw new Error("docket returned an error");
    }
    const projectsData = await projectsResponse.json();
    const issuesData = await issuesResponse.json();
    if (token !== state.refreshToken) return;

    state.projectsWithIssues = projectsData.projects_with_issues || [];
    state.availableProjects = projectsData.available_projects || [];
    const knownProject =
      state.projectsWithIssues.some((project) => project.name === state.project) ||
      state.availableProjects.includes(state.project);
    if (state.project && !knownProject) {
      state.project = null;
      writeUrl();
      return refresh({ silent });
    }
    state.issues = issuesData.issues || [];
    renderBoard();
  } catch {
    if (token !== state.refreshToken) return;
    els.grid.replaceChildren();
    setVisibleCount(0);
    const panel = statusPanel(
      "Could not load issues",
      "Check that docket is running, then try again.",
      { error: true },
    );
    const retry = document.createElement("button");
    retry.type = "button";
    retry.className = "btn btn-tonal";
    retry.textContent = "Retry";
    retry.addEventListener("click", () => refresh());
    panel.append(retry);
  }
}

function showError(message) {
  els.error.textContent = message;
  els.error.hidden = false;
}

function hideError() {
  els.error.textContent = "";
  els.error.hidden = true;
}

function populateProjects(issue) {
  const names = [...state.availableProjects];
  if (issue && !names.includes(issue.project)) names.push(issue.project);
  names.sort((a, b) => a.localeCompare(b, undefined, { sensitivity: "base" }));

  els.project.replaceChildren();
  if (names.length === 0) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "No projects under ~/dev";
    option.disabled = true;
    option.selected = true;
    els.project.append(option);
    return;
  }
  for (const name of names) {
    const option = document.createElement("option");
    option.value = name;
    option.textContent = name;
    els.project.append(option);
  }

  let preferred = null;
  if (issue) preferred = issue.project;
  else if (state.project && names.includes(state.project)) preferred = state.project;
  else {
    const last = readLastProject();
    if (last && names.includes(last)) preferred = last;
  }
  els.project.value = preferred || names[0];
}

function updateCounter() {
  const length = els.text.value.length;
  if (length >= 4500) {
    els.textCount.hidden = false;
    els.textCount.textContent = `${length.toLocaleString("en-US")} / 5,000`;
  } else {
    els.textCount.hidden = true;
  }
}

function resetConfirm() {
  state.confirmingDelete = false;
  els.confirm.hidden = true;
  els.foot.hidden = false;
  els.deleteButton.hidden = state.editingId === null;
}

function openEditor(issue = null) {
  state.editingId = issue ? issue.id : null;
  state.confirmingDelete = false;
  closeMenu({ focusFilter: false });
  hideError();
  resetConfirm();

  els.editorTitle.textContent = issue ? "Edit issue" : "New issue";
  els.submit.textContent = issue ? "Save changes" : "Add issue";
  els.deleteButton.hidden = !issue;
  els.text.value = issue ? issue.text : "";
  populateProjects(issue);
  const selectedState = issue ? issue.state : "open";
  for (const input of els.editorForm.querySelectorAll('input[name="state"]')) {
    input.checked = input.value === selectedState;
  }
  updateCounter();
  els.editor.showModal();
  els.text.focus();
  els.text.setSelectionRange(els.text.value.length, els.text.value.length);
}

function closeEditor() {
  if (els.editor.open) els.editor.close();
}

async function saveIssue(event) {
  event.preventDefault();
  if (state.confirmingDelete) return;
  const text = els.text.value.trim();
  const project = els.project.value;
  const stateInput = els.editorForm.querySelector('input[name="state"]:checked');
  const issueState = stateInput ? stateInput.value : "open";

  if (!text) {
    showError("Issue text is required.");
    els.text.focus();
    return;
  }
  if (text.length > 5000) {
    showError("Issue text must be 5,000 characters or fewer.");
    return;
  }
  if (!project) {
    showError("Choose a project.");
    return;
  }

  const editing = state.editingId !== null;
  els.submit.disabled = true;
  hideError();
  try {
    const response = await fetch(
      editing ? `/api/issues/${state.editingId}` : "/api/issues",
      {
        method: editing ? "PATCH" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, project, state: issueState }),
      },
    );
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      showError(data.error || "Could not save the issue.");
      return;
    }
    rememberProject(project);
    closeEditor();
  } catch {
    showError("Could not reach docket. Try again.");
  } finally {
    els.submit.disabled = false;
  }
}

async function deleteIssue() {
  if (state.editingId === null) return;
  els.confirmDelete.disabled = true;
  hideError();
  try {
    const response = await fetch(`/api/issues/${state.editingId}`, {
      method: "DELETE",
    });
    if (!response.ok && response.status !== 404) {
      const data = await response.json().catch(() => ({}));
      showError(data.error || "Could not delete the issue.");
      return;
    }
    closeEditor();
    els.fab.focus();
  } catch {
    showError("Could not reach docket. Try again.");
  } finally {
    els.confirmDelete.disabled = false;
  }
}

els.filter.addEventListener("click", () => {
  if (els.menu.hidden) openMenu();
  else closeMenu();
});

els.filter.addEventListener("keydown", (event) => {
  if (["ArrowDown", "ArrowUp", "Enter", " "].includes(event.key)) {
    event.preventDefault();
    openMenu();
  } else if (event.key === "Escape") {
    closeMenu();
  }
});

els.menu.addEventListener("keydown", (event) => {
  const options = [...els.menu.querySelectorAll('[role="option"]')];
  if (event.key === "ArrowDown") {
    event.preventDefault();
    setActive(activeIndex + 1);
  } else if (event.key === "ArrowUp") {
    event.preventDefault();
    setActive(activeIndex - 1);
  } else if (event.key === "Home") {
    event.preventDefault();
    setActive(0);
  } else if (event.key === "End") {
    event.preventDefault();
    setActive(options.length - 1);
  } else if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    const option = options[activeIndex];
    if (option) selectProject(option.dataset.project || null);
  } else if (event.key === "Escape") {
    event.preventDefault();
    closeMenu();
  } else if (event.key === "Tab") {
    closeMenu({ focusFilter: false });
  }
});

document.addEventListener("click", (event) => {
  if (els.menu.hidden) return;
  if (els.toolbar.contains(event.target) || els.menu.contains(event.target)) return;
  closeMenu({ focusFilter: false });
});

els.settledToggle.addEventListener("change", () => {
  state.settled = els.settledToggle.checked;
  writeUrl();
  refresh();
});

els.fab.addEventListener("click", () => openEditor());

els.editorForm.addEventListener("submit", saveIssue);
els.editorForm.addEventListener("input", updateCounter);
els.deleteButton.addEventListener("click", () => {
  state.confirmingDelete = true;
  els.deleteButton.hidden = true;
  els.foot.hidden = true;
  els.confirm.hidden = false;
  els.confirmCancel.focus();
});
els.confirmCancel.addEventListener("click", resetConfirm);
els.confirmDelete.addEventListener("click", deleteIssue);
els.cancel.addEventListener("click", closeEditor);
els.close.addEventListener("click", closeEditor);

els.editor.addEventListener("close", () => {
  state.editingId = null;
  state.confirmingDelete = false;
  resetConfirm();
  hideError();
  refresh();
});

window.addEventListener("focus", () => {
  if (!els.editor.open) refresh({ silent: true });
});
document.addEventListener("visibilitychange", () => {
  document.documentElement.classList.toggle("is-hidden", document.hidden);
  if (!document.hidden && !els.editor.open) refresh({ silent: true });
});

readUrl();
document.documentElement.classList.toggle("is-hidden", document.hidden);
els.settledToggle.checked = state.settled;
refresh();

window.docketBack = () => {
  if (els.editor.open) {
    closeEditor();
    return true;
  }
  if (!els.menu.hidden) {
    closeMenu();
    return true;
  }
  return false;
};
