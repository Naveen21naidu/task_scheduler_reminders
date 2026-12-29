/* Apply the saved theme before the page paints to avoid a flash. */
(function () {
  const saved = localStorage.getItem("taskflow-theme");
  const theme = saved === "dark" || saved === "light" ? saved : "light";
  document.documentElement.dataset.theme = theme;
  document.documentElement.style.colorScheme = theme;
})();
