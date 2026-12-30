(function () {
  const root = document.documentElement;
  const params = new URLSearchParams(window.location.search);
  const qTheme = params.get("theme");
  const saved = localStorage.getItem("theme");
  const prefersLight = window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches;
  const initial = (qTheme === "dark" || qTheme === "light")
    ? qTheme
    : (saved || (prefersLight ? "light" : "dark"));
  if (qTheme === "dark" || qTheme === "light") {
    try { localStorage.setItem("theme", qTheme); } catch (e) {}
  }
  root.setAttribute("data-theme", initial);

  const btn = document.getElementById("themeToggle");
  function syncLabel() {
    if (btn) btn.textContent = root.getAttribute("data-theme") === "light" ? "深色模式" : "浅色模式";
  }
  if (btn) {
    btn.addEventListener("click", function () {
      const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
      syncLabel();
    });
    syncLabel();
  }
  window.addEventListener("storage", function (e) {
    if (e.key === "theme" && (e.newValue === "light" || e.newValue === "dark")) {
      root.setAttribute("data-theme", e.newValue);
      syncLabel();
    }
  });

  /* 1. Demote inline math <code> pills to clean borderless academic math typography */
  const CODE_LIKE_RE = /(\.(py|cpp|hpp|c|h|cc|yaml|yml|json|html|css|js|sh|md|txt|webp|png|pt|onnx|urdf|xml)\b|\/[A-Za-z0-9_.-]+|--[a-z]|::|->|__[a-z])/i;
  const MATH_CHAR_RE = /[∈∉ℝℤℂℕ𝔼𝒩⪰≻⪯≺≤≥≠≈≡×·±−∞∑∏∫∂∇√‖∥⟨⟩→⟹↦↔αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΦΨΩ̂̇̃̄⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉]/;
  const SHORT_EXPR_RE = /^[A-Za-z0-9_+\-*/=<>().,:\s[\]{}|^~'′″]+$/;
  const CODE_IDENT_RE = /^[a-z][a-z0-9_]{3,}$/;

  const SUB_TOKEN_RE = /([A-Za-zα-ωΑ-ΩπθτλσωμρξϕψηϵκΔ∇ℒℱ𝒟̂̇̃̄])_([A-Za-z0-9α-ωθω,+−\-]{1,10})/g;

  function renderMathSubscripts(el) {
    if (el.children.length > 0) return;
    const raw = el.textContent || "";
    if (raw.indexOf("_") === -1) return;
    SUB_TOKEN_RE.lastIndex = 0;
    let last = 0;
    let m;
    const frag = document.createDocumentFragment();
    let matched = false;
    while ((m = SUB_TOKEN_RE.exec(raw)) !== null) {
      matched = true;
      if (m.index > last) frag.appendChild(document.createTextNode(raw.slice(last, m.index)));
      frag.appendChild(document.createTextNode(m[1]));
      const sub = document.createElement("sub");
      sub.textContent = m[2];
      frag.appendChild(sub);
      last = m.index + m[0].length;
    }
    if (!matched) return;
    if (last < raw.length) frag.appendChild(document.createTextNode(raw.slice(last)));
    el.textContent = "";
    el.appendChild(frag);
  }

  const SINGLE_VAR_RE = /^[A-Za-z]$/;
  const UNIT_NUM_RE = /^[+\-−±]?\d+(?:\.\d+)?(?:\s*(?:%|ms|s|Hz|kHz|m|mm|cm|rad|deg|N|Nm|kg|GB|MB|fps|×|x)(?:\/s²?|\/s)?)?$/;

  document.querySelectorAll("article code").forEach(function (el) {
    if (el.closest("pre, .code-head, .code-wrap")) return;
    const txt = (el.textContent || "").trim();
    if (!txt || CODE_LIKE_RE.test(txt)) return;
    if (CODE_IDENT_RE.test(txt) && txt.indexOf("_") !== -1 && txt.length >= 6) return;
    const hasSubSup = el.querySelector("sub, sup") !== null;
    if (
      hasSubSup ||
      MATH_CHAR_RE.test(txt) ||
      SINGLE_VAR_RE.test(txt) ||
      UNIT_NUM_RE.test(txt) ||
      (txt.length <= 28 && SHORT_EXPR_RE.test(txt) && /[=<>^_+\-*/]/.test(txt))
    ) {
      el.classList.add("is-math");
      renderMathSubscripts(el);
    }
  });

  /* 2. TOC Scroll-Spy */
  const tocLinks = Array.from(document.querySelectorAll(".toc a[href^='#']"));
  if (tocLinks.length > 0) {
    const sections = tocLinks
      .map(function (a) {
        const id = a.getAttribute("href").slice(1);
        const sec = document.getElementById(id);
        return sec ? { link: a, sec: sec } : null;
      })
      .filter(Boolean);

    function updateActive() {
      const y = window.scrollY + 110;
      let current = sections[0];
      for (let i = 0; i < sections.length; i++) {
        if (sections[i].sec.offsetTop <= y) current = sections[i];
      }
      sections.forEach(function (item) {
        item.link.classList.toggle("active", item === current);
      });
    }

    let ticking = false;
    window.addEventListener(
      "scroll",
      function () {
        if (!ticking) {
          window.requestAnimationFrame(function () {
            updateActive();
            ticking = false;
          });
          ticking = true;
        }
      },
      { passive: true }
    );
    updateActive();
  }

  /* 3. Copy Button for Code Blocks */
  document.querySelectorAll(".code-wrap").forEach(function (wrap) {
    const head = wrap.querySelector(".code-head");
    const pre = wrap.querySelector("pre.code-block");
    if (!head || !pre) return;
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "copy-btn";
    copyBtn.textContent = "复制";
    copyBtn.addEventListener("click", function () {
      const code = pre.textContent || "";
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(code).then(function () {
          copyBtn.textContent = "已复制";
          setTimeout(function () {
            copyBtn.textContent = "复制";
          }, 1500);
        });
      }
    });
    const rightSpan = head.lastElementChild;
    if (rightSpan && rightSpan !== head.firstElementChild) {
      const group = document.createElement("span");
      group.className = "code-head-right";
      rightSpan.parentNode.insertBefore(group, rightSpan);
      group.appendChild(rightSpan);
      group.appendChild(copyBtn);
    } else {
      head.appendChild(copyBtn);
    }
  });

  /* 4. Reading Progress Bar & Floating Back-to-Top Button */
  const progressBar = document.createElement("div");
  progressBar.className = "read-progress";
  document.body.appendChild(progressBar);

  const topBtn = document.createElement("button");
  topBtn.type = "button";
  topBtn.className = "back-top-btn";
  topBtn.setAttribute("aria-label", "回到顶部");
  topBtn.textContent = "↑ 顶部";
  topBtn.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  document.body.appendChild(topBtn);

  function updateScrollUI() {
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const pct = docHeight > 0 ? Math.min(100, Math.max(0, (scrollTop / docHeight) * 100)) : 0;
    progressBar.style.width = pct.toFixed(1) + "%";
    topBtn.classList.toggle("visible", scrollTop > 520);
  }

  window.addEventListener("scroll", updateScrollUI, { passive: true });
  updateScrollUI();
})();
