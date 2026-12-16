(() => {
  "use strict";

  const state = {
    view: "dashboard",
    projects: [],
    selectedProjectId: null,
    selectedStoryId: null,
    currentProject: null,
    currentStories: [],
    currentTasks: [],
    tasksLoading: false,
    taskError: null,
    jobs: [],
    projectRequest: 0,
    jobsLoading: false,
    dialogContext: null,
    toastTimer: null,
  };

  const panels = document.querySelectorAll("[data-view-panel]");
  const navButtons = document.querySelectorAll("[data-view-target]");
  const pageHeading = document.getElementById("page-heading");
  const projectList = document.getElementById("project-list");
  const projectDetail = document.getElementById("project-detail");
  const reportsList = document.getElementById("reports-list");
  const entityDialog = document.getElementById("entity-dialog");
  const entityForm = document.getElementById("entity-form");
  const toast = document.getElementById("toast-message");

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character]);
  }

  async function api(url, options = {}) {
    const headers = { Accept: "application/json", ...options.headers };
    if (options.body) headers["Content-Type"] = "application/json";

    let response;
    try {
      response = await fetch(url, { ...options, headers });
    } catch (error) {
      throw new Error("Could not reach SprintFlow. Check your connection and try again.");
    }

    if (response.status === 204) return null;

    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
      ? await response.json()
      : await response.text();

    if (!response.ok) {
      const detail = payload && typeof payload === "object" ? payload.detail : payload;
      const message = Array.isArray(detail)
        ? detail.map((item) => item.msg || "Invalid input").join(", ")
        : detail || `Request failed (${response.status})`;
      throw new Error(String(message));
    }
    return payload;
  }

  function showToast(message, isError = false) {
    window.clearTimeout(state.toastTimer);
    toast.textContent = message;
    toast.classList.toggle("error", isError);
    toast.hidden = false;
    state.toastTimer = window.setTimeout(() => {
      toast.hidden = true;
    }, 4200);
  }

  function showLoading(container, message) {
    container.innerHTML = `<div class="loading-state"><span class="spinner" aria-hidden="true"></span>${escapeHtml(message)}</div>`;
  }

  function formatDate(value, options = {}) {
    if (!value) return "Just now";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "";
    return new Intl.DateTimeFormat(undefined, options).format(date);
  }

  function statusBadge(status) {
    const allowed = ["pending", "processing", "completed", "failed"];
    const value = allowed.includes(status) ? status : "pending";
    return `<span class="status-badge status-${value}">${escapeHtml(value)}</span>`;
  }

  function projectMonogram(name) {
    return escapeHtml(String(name || "S").trim().slice(0, 1).toUpperCase() || "S");
  }

  function setView(view, projectId = null) {
    const titles = { dashboard: "Dashboard", projects: "Projects", reports: "Reports" };
    if (!titles[view]) return;

    state.view = view;
    panels.forEach((panel) => {
      panel.hidden = panel.dataset.viewPanel !== view;
    });
    navButtons.forEach((button) => {
      if (button.dataset.viewTarget) {
        button.classList.toggle("active", button.dataset.viewTarget === view && button.classList.contains("nav-link"));
      }
    });
    pageHeading.textContent = titles[view];
    closeSidebar();

    if (view === "dashboard") refreshDashboard();
    if (view === "projects") loadProjects(projectId);
    if (view === "reports") loadJobs();
  }

  async function refreshDashboard() {
    try {
      const [projects, stories, tasks, jobs] = await Promise.all([
        api("/projects"),
        api("/stories"),
        api("/tasks"),
        api("/jobs"),
      ]);
      document.getElementById("stat-projects").textContent = projects.length;
      document.getElementById("stat-stories").textContent = stories.length;
      document.getElementById("stat-tasks").textContent = tasks.length;
      state.projects = projects;
      state.jobs = jobs;
      renderDashboardProjects(projects);
      renderDashboardJobs(jobs);
    } catch (error) {
      showToast(error.message, true);
    }
  }

  function renderDashboardProjects(projects) {
    const container = document.getElementById("dashboard-projects");
    const recent = [...projects]
      .sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at))
      .slice(0, 5);
    if (!recent.length) {
      container.innerHTML = `
        <div class="empty-state compact-empty">
          <span class="empty-state-mark">+</span>
          <div><strong>No projects yet</strong><p>Create your first project to get started.</p></div>
        </div>`;
      return;
    }
    container.innerHTML = recent.map((project) => `
      <button class="recent-project-row" type="button" data-view-target="projects" data-project-id="${project.id}">
        <span class="project-monogram">${projectMonogram(project.name)}</span>
        <span class="recent-project-copy">
          <span class="recent-project-name">${escapeHtml(project.name)}</span>
          <span class="recent-project-description">${escapeHtml(project.description || "No description yet")}</span>
        </span>
        <span class="recent-date">${escapeHtml(formatDate(project.updated_at, { month: "short", day: "2-digit" }))}</span>
        <span class="row-arrow" aria-hidden="true">›</span>
      </button>`).join("");
  }

  function renderDashboardJobs(jobs) {
    const container = document.getElementById("dashboard-jobs");
    const recent = [...jobs]
      .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
      .slice(0, 5);
    if (!recent.length) {
      container.innerHTML = `
        <div class="empty-state compact-empty">
          <span class="empty-state-mark">✦</span>
          <div><strong>No reports yet</strong><p>Generate a health report to see it here.</p></div>
        </div>`;
      return;
    }
    container.innerHTML = recent.map((job) => `
      <div class="activity-row">
        <span class="activity-icon" aria-hidden="true">✦</span>
        <span class="activity-copy">
          <span class="activity-title">${escapeHtml(job.job_type.replaceAll("_", " "))}</span>
          <span class="activity-date">${escapeHtml(formatDate(job.created_at, { month: "short", day: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }))}</span>
        </span>
        ${statusBadge(job.status)}
      </div>`).join("");
  }

  async function loadProjects(preferredProjectId = state.selectedProjectId, preferredStoryId = state.selectedStoryId) {
    showLoading(projectList, "Loading projects...");
    try {
      const projects = await api("/projects");
      state.projects = projects;
      const preferredExists = projects.some((project) => project.id === Number(preferredProjectId));
      const selectedId = preferredExists
        ? Number(preferredProjectId)
        : (projects[0] ? projects[0].id : null);
      renderProjectList();
      if (selectedId === null) {
        state.selectedProjectId = null;
        state.selectedStoryId = null;
        state.currentProject = null;
        state.currentStories = [];
        state.currentTasks = [];
        state.tasksLoading = false;
        state.taskError = null;
        renderProjectDetail();
      } else {
        await selectProject(selectedId, preferredStoryId);
      }
    } catch (error) {
      showLoading(projectList, "Projects could not be loaded.");
      showToast(error.message, true);
    }
  }

  function renderProjectList() {
    const countLabel = document.getElementById("project-count-label");
    countLabel.textContent = `${state.projects.length} ${state.projects.length === 1 ? "project" : "projects"}`;
    if (!state.projects.length) {
      projectList.innerHTML = `
        <div class="empty-state project-list-empty">
          <span class="empty-state-mark">+</span>
          <div><strong>No projects yet</strong><p>Add one to start planning.</p></div>
        </div>`;
      return;
    }
    projectList.innerHTML = state.projects.map((project) => `
      <button
        class="project-item${project.id === state.selectedProjectId ? " selected" : ""}"
        type="button"
        data-action="select-project"
        data-id="${project.id}"
        aria-current="${project.id === state.selectedProjectId ? "true" : "false"}"
      >
        <span class="project-monogram">${projectMonogram(project.name)}</span>
        <span class="project-item-copy">
          <span class="project-item-name">${escapeHtml(project.name)}</span>
          <span class="project-item-date">Updated ${escapeHtml(formatDate(project.updated_at, { month: "short", day: "numeric" }))}</span>
        </span>
        <span class="row-arrow" aria-hidden="true">›</span>
      </button>`).join("");
  }

  async function selectProject(projectId, preferredStoryId = null) {
    const requestId = ++state.projectRequest;
    state.selectedProjectId = Number(projectId);
    state.selectedStoryId = preferredStoryId ? Number(preferredStoryId) : null;
    state.currentProject = null;
    state.currentStories = [];
    state.currentTasks = [];
    state.tasksLoading = false;
    state.taskError = null;
    renderProjectList();
    showLoading(projectDetail, "Loading project details...");
    try {
      const [project, stories] = await Promise.all([
        api(`/projects/${projectId}`),
        api(`/projects/${projectId}/stories`),
      ]);
      if (requestId !== state.projectRequest) return;
      state.currentProject = project;
      state.currentStories = stories;
      if (!stories.some((story) => story.id === state.selectedStoryId)) state.selectedStoryId = null;
      state.tasksLoading = state.selectedStoryId !== null;
      renderProjectDetail();
      if (state.selectedStoryId !== null) await loadStoryTasks(state.selectedStoryId);
    } catch (error) {
      if (requestId === state.projectRequest) {
        projectDetail.innerHTML = `<div class="empty-state detail-empty"><div><strong>Project unavailable</strong><p>${escapeHtml(error.message)}</p></div></div>`;
      }
      showToast(error.message, true);
    }
  }

  function renderProjectDetail() {
    const project = state.currentProject;
    if (!project) {
      projectDetail.innerHTML = `
        <div class="empty-state detail-empty">
          <span class="empty-state-mark">▦</span>
          <div><strong>Select a project</strong><p>Choose a project to see its stories and tasks.</p></div>
        </div>`;
      return;
    }

    const storiesMarkup = state.currentStories.length
      ? state.currentStories.map((story) => `
          <div class="story-row${story.id === state.selectedStoryId ? " selected" : ""}">
            <button class="story-select" type="button" data-action="select-story" data-id="${story.id}">
              <span class="story-mark" aria-hidden="true">◇</span>
              <span class="story-copy">
                <span class="story-name">${escapeHtml(story.title)}</span>
                <span class="story-description">${escapeHtml(story.description || "No description")}</span>
              </span>
            </button>
            <span class="story-row-actions">
              <button class="small-action" type="button" data-action="edit-story" data-id="${story.id}" aria-label="Edit ${escapeHtml(story.title)}">Edit</button>
              <button class="small-action danger" type="button" data-action="delete-story" data-id="${story.id}" aria-label="Delete ${escapeHtml(story.title)}">Delete</button>
            </span>
          </div>`).join("")
      : `<div class="empty-state project-list-empty"><span class="empty-state-mark">◇</span><div><strong>No stories yet</strong><p>Add a story to define the work.</p></div></div>`;

    projectDetail.innerHTML = `
      <div class="project-detail-header">
        <div>
          <h2 class="project-detail-title">${escapeHtml(project.name)}</h2>
          <p class="project-detail-description">${escapeHtml(project.description || "No project description provided.")}</p>
        </div>
        <span class="action-group">
          <button class="small-action" type="button" data-action="edit-project" data-id="${project.id}">Edit</button>
          <button class="small-action danger" type="button" data-action="delete-project" data-id="${project.id}">Delete</button>
        </span>
      </div>
      <div class="subsection-heading">
        <h3 class="subsection-title">User stories <span class="count-pill">${state.currentStories.length}</span></h3>
        <button class="btn btn-outline-primary btn-sm" type="button" data-action="add-story">＋ Add story</button>
      </div>
      <div class="story-list">${storiesMarkup}</div>
      <div id="story-tasks-container">
        ${state.selectedStoryId ? renderTasksPanel() : ""}
      </div>`;
  }

  function renderTasksPanel() {
    const story = state.currentStories.find((item) => item.id === state.selectedStoryId);
    if (!story) return "";
    const tasksMarkup = state.tasksLoading
      ? `<div class="loading-state"><span class="spinner" aria-hidden="true"></span>Loading tasks...</div>`
      : state.taskError
        ? `<div class="task-empty">${escapeHtml(state.taskError)}</div>`
        : state.currentTasks.length
        ? state.currentTasks.map((task) => `
            <div class="task-row">
              <span class="task-check" aria-hidden="true"></span>
              <span class="task-title">
                ${escapeHtml(task.title)}
                ${task.description ? `<span class="task-description">${escapeHtml(task.description)}</span>` : ""}
              </span>
              <span class="story-row-actions">
                <button class="small-action" type="button" data-action="edit-task" data-id="${task.id}">Edit</button>
                <button class="small-action danger" type="button" data-action="delete-task" data-id="${task.id}">Delete</button>
              </span>
            </div>`).join("")
        : `<div class="task-empty">No tasks yet. Add the first actionable item for this story.</div>`;
    return `
      <section class="story-tasks-panel" aria-label="Tasks for ${escapeHtml(story.title)}">
        <div class="subsection-heading" style="margin-top:0">
          <h3 class="subsection-title">Tasks <span class="count-pill">${state.tasksLoading ? "…" : state.currentTasks.length}</span></h3>
          <button class="btn btn-outline-primary btn-sm" type="button" data-action="add-task">＋ Add task</button>
        </div>
        ${tasksMarkup}
      </section>`;
  }

  async function loadStoryTasks(storyId) {
    const selectedStoryId = Number(storyId);
    state.selectedStoryId = selectedStoryId;
    state.currentTasks = [];
    state.tasksLoading = true;
    state.taskError = null;
    renderProjectDetail();
    try {
      const tasks = await api(`/stories/${storyId}/tasks`);
      if (state.selectedStoryId !== selectedStoryId) return;
      state.currentTasks = tasks;
      state.tasksLoading = false;
      renderProjectDetail();
    } catch (error) {
      if (state.selectedStoryId === selectedStoryId) {
        state.tasksLoading = false;
        state.taskError = error.message;
        renderProjectDetail();
        showToast(error.message, true);
      }
    }
  }

  function openEntityDialog(kind, mode, item = null) {
    const labels = {
      project: { label: "Project name", title: mode === "edit" ? "Edit project" : "Create a project", eyebrow: "PROJECTS" },
      story: { label: "Story title", title: mode === "edit" ? "Edit user story" : "Create a user story", eyebrow: "USER STORIES" },
      task: { label: "Task title", title: mode === "edit" ? "Edit task" : "Create a task", eyebrow: "TASKS" },
    };
    const config = labels[kind];
    state.dialogContext = {
      kind,
      mode,
      itemId: item ? item.id : null,
      projectId: kind === "project" ? null : state.selectedProjectId,
      storyId: kind === "task" ? state.selectedStoryId : null,
    };
    document.getElementById("modal-eyebrow").textContent = config.eyebrow;
    document.getElementById("modal-title").textContent = config.title;
    document.getElementById("entity-label").textContent = config.label;
    const nameInput = document.getElementById("entity-name");
    nameInput.name = kind === "project" ? "name" : "title";
    nameInput.value = item ? (kind === "project" ? item.name : item.title) : "";
    nameInput.placeholder = kind === "project" ? "e.g. Mobile app launch" : `Add a ${kind === "story" ? "story" : "task"} title`;
    document.getElementById("entity-description").value = item ? (item.description || "") : "";
    document.getElementById("modal-submit").textContent = mode === "edit" ? "Save changes" : `Create ${kind === "story" ? "story" : kind}`;
    entityDialog.showModal();
    nameInput.focus();
  }

  async function saveEntity(event) {
    event.preventDefault();
    if (!state.dialogContext) return;
    const context = state.dialogContext;
    const name = document.getElementById("entity-name").value.trim();
    const description = document.getElementById("entity-description").value.trim() || null;
    const payload = context.kind === "project"
      ? { name, description }
      : { title: name, description };
    let url;
    if (context.kind === "project") {
      url = context.mode === "edit" ? `/projects/${context.itemId}` : "/projects";
    } else if (context.kind === "story") {
      url = context.mode === "edit"
        ? `/stories/${context.itemId}`
        : `/projects/${context.projectId}/stories`;
    } else {
      url = context.mode === "edit"
        ? `/tasks/${context.itemId}`
        : `/stories/${context.storyId}/tasks`;
    }

    const submit = document.getElementById("modal-submit");
    const originalText = submit.textContent;
    submit.disabled = true;
    submit.textContent = "Saving...";
    try {
      const saved = await api(url, {
        method: context.mode === "edit" ? "PUT" : "POST",
        body: JSON.stringify(payload),
      });
      entityDialog.close();
      state.dialogContext = null;
      showToast(`${context.kind === "story" ? "User story" : context.kind} ${context.mode === "edit" ? "updated" : "created"}.`);
      if (context.kind === "project") {
        await loadProjects(saved.id, null);
      } else if (context.kind === "story") {
        await loadProjects(context.projectId, saved.id);
      } else {
        await loadProjects(context.projectId, context.storyId);
      }
    } catch (error) {
      showToast(error.message, true);
    } finally {
      submit.disabled = false;
      submit.textContent = originalText;
    }
  }

  async function deleteItem(kind, item) {
    const label = kind === "story" ? "user story" : kind;
    const name = kind === "project" ? item.name : item.title;
    if (!window.confirm(`Delete "${name}"? This action cannot be undone.`)) return;
    const urls = {
      project: `/projects/${item.id}`,
      story: `/stories/${item.id}`,
      task: `/tasks/${item.id}`,
    };
    try {
      await api(urls[kind], { method: "DELETE" });
      showToast(`${label[0].toUpperCase()}${label.slice(1)} deleted.`);
      if (kind === "project") {
        await loadProjects(null, null);
      } else if (kind === "story") {
        const selectedStory = state.selectedStoryId === item.id ? null : state.selectedStoryId;
        await loadProjects(state.selectedProjectId, selectedStory);
      } else {
        await loadProjects(state.selectedProjectId, state.selectedStoryId);
      }
    } catch (error) {
      showToast(error.message, true);
    }
  }

  function renderReportResult(result) {
    if (!result || typeof result !== "object") return "";
    const totals = result.totals || {};
    const metrics = [
      ["Projects", totals.projects],
      ["Stories", totals.user_stories],
      ["Tasks", totals.tasks],
      ["Stories without tasks", totals.stories_without_tasks],
      ["Projects without stories", totals.projects_without_stories],
    ].filter(([, value]) => value !== undefined);
    const observations = Array.isArray(result.observations) ? result.observations : [];
    const projects = Array.isArray(result.projects) ? result.projects : [];
    return `
      <div class="report-result">
        <p class="report-summary">${escapeHtml(result.summary || "Sprint health report is ready.")}</p>
        <div class="report-metrics">
          ${metrics.map(([label, value]) => `<span class="report-metric"><strong>${escapeHtml(value)}</strong>${escapeHtml(label)}</span>`).join("")}
          ${result.average_tasks_per_story !== undefined ? `<span class="report-metric"><strong>${escapeHtml(result.average_tasks_per_story)}</strong>Tasks / story</span>` : ""}
        </div>
        ${observations.length ? `<ul class="report-observations">${observations.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>` : ""}
        ${projects.length ? `
          <div class="report-projects">
            ${projects.map((project) => `
              <div class="report-project-row">
                <span>${escapeHtml(project.project_name || "Project")}</span>
                <span>${escapeHtml(project.user_stories ?? 0)} stories · ${escapeHtml(project.tasks ?? 0)} tasks</span>
              </div>`).join("")}
          </div>` : ""}
      </div>`;
  }

  function renderJobs() {
    const jobs = [...state.jobs].sort((a, b) => {
      const dateOrder = new Date(b.created_at) - new Date(a.created_at);
      return dateOrder || b.id - a.id;
    });
    renderDashboardJobs(state.jobs);
    if (!jobs.length) {
      reportsList.innerHTML = `
        <div class="empty-state compact-empty">
          <span class="empty-state-mark">✦</span>
          <div><strong>No background jobs yet</strong><p>Generate a sprint health report to see its progress here.</p></div>
        </div>`;
      return;
    }
    reportsList.innerHTML = jobs.map((job) => `
      <article class="job-card">
        <div class="job-card-header">
          <div>
            <h3 class="job-card-title">${escapeHtml(job.job_type.replaceAll("_", " "))}</h3>
            <div class="job-meta">
              Job #${escapeHtml(job.id)} · ${escapeHtml(formatDate(job.created_at, { month: "short", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit" }))}
              · Attempt ${escapeHtml(job.attempt_count)} of ${escapeHtml(job.max_attempts)}
            </div>
          </div>
          ${statusBadge(job.status)}
        </div>
        ${job.status === "processing" ? `<div class="job-meta"><span class="spinner" style="display:inline-block;width:11px;height:11px;vertical-align:-2px;margin-right:5px"></span>Report is being generated...</div>` : ""}
        ${job.last_error ? `<div class="job-error"><strong>Latest error:</strong> ${escapeHtml(job.last_error)}</div>` : ""}
        ${job.result ? renderReportResult(job.result) : ""}
        ${job.status === "failed" ? `
          <div class="job-actions">
            <button class="btn btn-outline-primary btn-sm" type="button" data-action="retry-job" data-id="${job.id}">Retry report</button>
          </div>` : ""}
      </article>`).join("");
  }

  async function loadJobs(silent = false) {
    if (state.jobsLoading) return;
    state.jobsLoading = true;
    if (!silent) showLoading(reportsList, "Loading reports...");
    try {
      state.jobs = await api("/jobs");
      renderJobs();
    } catch (error) {
      if (!silent) showLoading(reportsList, "Reports could not be loaded.");
      showToast(error.message, true);
    } finally {
      state.jobsLoading = false;
    }
  }

  async function generateReport() {
    const buttons = document.querySelectorAll('[data-action="generate-report"]');
    buttons.forEach((button) => { button.disabled = true; });
    try {
      await api("/jobs/sprint-health-report", { method: "POST" });
      showToast("Sprint health report queued.");
      if (state.view !== "reports") {
        setView("reports");
      } else {
        await loadJobs();
      }
    } catch (error) {
      showToast(error.message, true);
    } finally {
      buttons.forEach((button) => { button.disabled = false; });
    }
  }

  async function retryJob(jobId) {
    try {
      await api(`/jobs/${jobId}/retry`, { method: "POST" });
      showToast("Report retry queued.");
      await loadJobs();
    } catch (error) {
      showToast(error.message, true);
    }
  }

  function handleProjectAction(event) {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    const action = button.dataset.action;
    const id = Number(button.dataset.id);
    if (action === "select-project") {
      selectProject(id);
      return;
    }
    if (action === "add-story" && state.currentProject) {
      openEntityDialog("story", "create");
      return;
    }
    if (action === "select-story") {
      loadStoryTasks(id);
      return;
    }
    if (action === "edit-project" && state.currentProject) {
      openEntityDialog("project", "edit", state.currentProject);
      return;
    }
    if (action === "delete-project" && state.currentProject) {
      deleteItem("project", state.currentProject);
      return;
    }
    if (action === "edit-story") {
      const story = state.currentStories.find((item) => item.id === id);
      if (story) openEntityDialog("story", "edit", story);
      return;
    }
    if (action === "delete-story") {
      const story = state.currentStories.find((item) => item.id === id);
      if (story) deleteItem("story", story);
      return;
    }
    if (action === "add-task" && state.selectedStoryId) {
      openEntityDialog("task", "create");
      return;
    }
    if (action === "edit-task") {
      const task = state.currentTasks.find((item) => item.id === id);
      if (task) openEntityDialog("task", "edit", task);
      return;
    }
    if (action === "delete-task") {
      const task = state.currentTasks.find((item) => item.id === id);
      if (task) deleteItem("task", task);
    }
  }

  function closeSidebar() {
    document.getElementById("app-sidebar").classList.remove("is-open");
    document.getElementById("mobile-scrim").classList.remove("is-visible");
    document.getElementById("menu-toggle").setAttribute("aria-expanded", "false");
  }

  document.addEventListener("click", (event) => {
    const viewButton = event.target.closest("[data-view-target]");
    if (viewButton) {
      event.preventDefault();
      const projectId = viewButton.dataset.projectId || null;
      setView(viewButton.dataset.viewTarget, projectId);
      return;
    }
    const actionButton = event.target.closest("[data-action]");
    if (!actionButton) return;
    const { action, id } = actionButton.dataset;
    if (action === "add-project") openEntityDialog("project", "create");
    if (action === "generate-report") generateReport();
    if (action === "refresh-jobs") loadJobs();
    if (action === "retry-job") retryJob(id);
  });

  projectList.addEventListener("click", handleProjectAction);
  projectDetail.addEventListener("click", handleProjectAction);
  entityForm.addEventListener("submit", saveEntity);

  document.querySelectorAll("[data-close-dialog]").forEach((button) => {
    button.addEventListener("click", () => entityDialog.close());
  });
  entityDialog.addEventListener("click", (event) => {
    if (event.target === entityDialog) entityDialog.close();
  });

  const menuToggle = document.getElementById("menu-toggle");
  const sidebar = document.getElementById("app-sidebar");
  const mobileScrim = document.getElementById("mobile-scrim");
  menuToggle.addEventListener("click", () => {
    const isOpen = sidebar.classList.toggle("is-open");
    mobileScrim.classList.toggle("is-visible", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
  });
  mobileScrim.addEventListener("click", closeSidebar);

  document.getElementById("today-label").textContent = formatDate(new Date(), {
    weekday: "short",
    month: "short",
    day: "numeric",
  });

  window.setInterval(() => {
    const hasActiveJobs = state.jobs.some((job) => job.status === "pending" || job.status === "processing");
    if (state.view === "reports" && hasActiveJobs && !state.jobsLoading) loadJobs(true);
  }, 2500);

  refreshDashboard();
})();
