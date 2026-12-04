(function () {
  const saved = localStorage.getItem("theme");
  const root = document.documentElement;
  if (saved) root.setAttribute("data-theme", saved);

  const btn = document.getElementById("themeToggle");
  if (!btn) return;

  function syncLabel() {
    btn.textContent = root.getAttribute("data-theme") === "light" ? "深色模式" : "浅色模式";
  }

  btn.addEventListener("click", function () {
    const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
    root.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    syncLabel();
  });

  syncLabel();
})();
