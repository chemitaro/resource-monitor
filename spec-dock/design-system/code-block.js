/* コードの枠（言語名、題、コピーのボタン）。ds.js（説明資料）と、Dashboard の人のタスクの本文が、同じこの部品を使う。
   window.DSCode を作るだけで、ページには触らない。見た目は ds.css の .ds-code。 */
(() => {
  "use strict";

  const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ESC[c]);
  const ICONS = {
    copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
    file: '<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5"/>',
  };
  const icon = name => `<svg class="ds-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${ICONS[name]}</svg>`;

  const LANG_LABELS = {
    ts: "TypeScript", typescript: "TypeScript", tsx: "TSX", js: "JavaScript", javascript: "JavaScript", jsx: "JSX",
    py: "Python", python: "Python", sh: "Shell", bash: "Bash", zsh: "Zsh", shell: "Shell", console: "Console",
    json: "JSON", yaml: "YAML", yml: "YAML", sql: "SQL", diff: "Diff", html: "HTML", css: "CSS", go: "Go",
    rust: "Rust", java: "Java", kotlin: "Kotlin", swift: "Swift", md: "Markdown", markdown: "Markdown", toml: "TOML",
    plantuml: "PlantUML", text: "テキスト", txt: "テキスト"
  };

  function lineSpans(lineHtmls, rawLines, language, hl, pins = null) {
    return lineHtmls.map((h, i) => {
      const cls = ["ds-line"];
      if (hl.has(i + 1)) cls.push("is-hl");
      if (language === "diff") {
        const c = rawLines[i]?.[0];
        if (c === "+") cls.push("is-add");
        else if (c === "-") cls.push("is-del");
      }
      const pin = pins?.get(i + 1);
      if (pin) cls.push("has-pin");
      return `<span class="${cls.join(" ")}"${pin ? ` data-line-pin="${pin}"` : ""}>${h}${pin ? `<button type="button" class="ds-pin" data-pin="${pin}" aria-label="解説${pin}を見る">${pin}</button>` : ""}</span>`;
    }).join("");
  }

  function html(text, { language = "", attrs = {}, flags = new Set(), hl = new Set() } = {}, pins = null) {
    const rawLines = text.split("\n");
    const title = attrs.title || attrs.file || "";
    const ln = flags.has("ln") || attrs.ln === "true";
    const label = LANG_LABELS[language] || language || "テキスト";
    const pinAttr = pins?.size ? ` data-pins="${[...pins].map(([line, n]) => `${line}:${n}`).join(",")}"` : "";
    return `<div class="ds-bleed"><figure class="ds-code ds-bleed__inner" data-lang="${esc(language)}" data-ln="${ln}" data-hl="${[...hl].join(",")}"${pinAttr} data-ds-hydrate="code">` +
      `<figcaption class="ds-code__bar">${title ? `<span class="ds-code__title">${icon("file")}${esc(title)}</span>` : ""}<span class="ds-code__lang">${esc(label)}</span>` +
      `<button class="ds-code__copy" type="button" aria-label="コードをコピーする">${icon("copy")}<span>コピー</span></button></figcaption>` +
      `<pre tabindex="0"><code>${lineSpans(rawLines.map(esc), rawLines, language, hl, pins)}</code></pre>` +
      `<template class="ds-code__raw">${esc(text)}</template></figure></div>`;
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      const area = document.createElement("textarea");
      area.value = text;
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.append(area);
      area.select();
      const ok = document.execCommand("copy");
      area.remove();
      return ok;
    }
  }
  function flashCopied(button) {
    const label = button.querySelector("span");
    const before = label?.textContent;
    button.dataset.copied = "true";
    if (label) label.textContent = "コピーしました";
    setTimeout(() => { button.dataset.copied = "false"; if (label) label.textContent = before; }, 1600);
  }

  /* 枠のコピーのボタン。写すのは、その枠の原文だけ */
  function hydrate(fig) {
    fig.querySelector(".ds-code__copy")?.addEventListener("click", async ({ currentTarget }) => {
      if (await copyText(fig.querySelector(".ds-code__raw").content.textContent)) flashCopied(currentTarget);
    });
  }

  /* 押せる状態の枠を1つ作る。中身はすべて html() が文字として埋める */
  function element(text, info) {
    const holder = document.createElement("template");
    holder.innerHTML = html(text, info);
    const box = document.importNode(holder.content.firstElementChild, true);
    hydrate(box.firstElementChild);
    return box;
  }

  window.DSCode = { html, element, lineSpans, copyText, flashCopied, hydrate };
})();
