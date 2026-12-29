document.addEventListener("DOMContentLoaded", () => {
  const root = document.documentElement;
  const themeButtons = document.querySelectorAll("[data-theme-toggle]");
  const updateThemeButtons = () => {
    const dark = root.dataset.theme === "dark";
    themeButtons.forEach((button) => {
      button.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
      const label = button.querySelector("[data-theme-label]");
      if (label) label.textContent = dark ? "Light mode" : "Dark mode";
      const icon = button.querySelector("[data-theme-icon]");
      if (icon) icon.textContent = dark ? "☀" : "☾";
    });
  };
  themeButtons.forEach((button) => button.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = next; root.style.colorScheme = next;
    localStorage.setItem("taskflow-theme", next); updateThemeButtons();
  }));
  updateThemeButtons();

  const search = document.querySelector("[data-task-search]");
  const filter = document.querySelector("[data-task-filter]");
  const cards = [...document.querySelectorAll("[data-task-card]")];
  const applyFilters = () => {
    const term = (search?.value || "").trim().toLowerCase();
    const status = filter?.value || "all";
    let visible = 0;
    cards.forEach((card) => {
      const matchesText = card.dataset.taskName.includes(term);
      const matchesStatus = status === "all" || card.dataset.taskStatus === status;
      card.hidden = !(matchesText && matchesStatus); if (!card.hidden) visible += 1;
    });
    const empty = document.querySelector("[data-filter-empty]");
    if (empty) {
      empty.hidden = cards.length === 0 || visible > 0;
      const title = empty.querySelector("strong");
      const detail = empty.querySelector("p");
      if (title) title.textContent = term ? `No tasks match “${term}”` : `No ${status === 'all' ? '' : status + ' '}tasks found`;
      if (detail) detail.textContent = 'Try changing your search or selecting a different status filter.';
    }
  };
  search?.addEventListener("input", applyFilters); filter?.addEventListener("change", applyFilters);

  document.querySelectorAll("[data-confirm]").forEach((link) => link.addEventListener("click", (event) => {
    if (!window.confirm(link.dataset.confirm || "Are you sure?")) event.preventDefault();
  }));

  const menuButton = document.querySelector("[data-mobile-menu]");
  const sidebar = document.querySelector("[data-sidebar]");
  menuButton?.addEventListener("click", () => {
    const isOpen = sidebar?.classList.toggle("is-open");
    menuButton.setAttribute('aria-expanded', String(Boolean(isOpen)));
    menuButton.setAttribute('aria-label', isOpen ? 'Close navigation' : 'Open navigation');
  });
  sidebar?.querySelectorAll('[data-nav-link]').forEach((link) => link.addEventListener('click', () => sidebar.classList.remove('is-open')));

  const dialog = document.querySelector('[data-logout-dialog]');
  document.querySelectorAll('[data-logout-link]').forEach((link) => link.addEventListener('click', (event) => {
    if (!dialog || typeof dialog.showModal !== 'function') {
      if (!window.confirm('Are you sure you want to log out?')) event.preventDefault();
      return;
    }
    event.preventDefault(); dialog.showModal();
  }));
  dialog?.querySelector('[data-logout-cancel]')?.addEventListener('click', () => dialog.close());
  dialog?.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });

  document.querySelectorAll('[data-task-form]').forEach((form) => {
    const name = form.querySelector('[name="task"]');
    const due = form.querySelector('[name="due_datetime"]');
    const feedback = form.querySelector('[data-form-feedback]');
    form.addEventListener('submit', (event) => {
      const cleanName = (name?.value || '').trim();
      let error = '';
      if (!cleanName) error = 'Enter a task name before saving.';
      else if (!due?.value || Number.isNaN(new Date(due.value).getTime())) error = 'Choose a valid due date and time.';
      if (error) {
        event.preventDefault();
        if (feedback) { feedback.textContent = error; feedback.hidden = false; }
        (error.includes('task name') ? name : due)?.focus();
      } else if (feedback) { feedback.hidden = true; feedback.textContent = ''; }
    });
    name?.addEventListener('input', () => { if (feedback) feedback.hidden = true; });
    due?.addEventListener('change', () => { if (feedback) feedback.hidden = true; });
  });
});
