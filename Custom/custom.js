(function () {
  "use strict";

  function relabelGraphToMonad(text) {
    if (!text || text.indexOf("Graph") === -1) return text;
    return text
      .replace(/Graph-Ansicht/g, "Monad")
      .replace(/\bGraph\b/g, "Monad");
  }

  function shouldSkipForLabelPatch(node) {
    var p = node.parentElement;
    if (!p) return true;
    if (p.closest(".ls-block")) return true;
    if (p.closest("pre") || p.closest("code")) return true;
    return false;
  }

  function renameGraphUiLabels() {
    var root = document.getElementById("root");
    if (!root) return;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var batch = [];
    var tn;
    while ((tn = walker.nextNode())) {
      if (!tn.nodeValue || tn.nodeValue.indexOf("Graph") === -1) continue;
      if (shouldSkipForLabelPatch(tn)) continue;
      batch.push(tn);
    }
    var i;
    for (i = 0; i < batch.length; i++) {
      var next = relabelGraphToMonad(batch[i].nodeValue);
      if (next !== batch[i].nodeValue) batch[i].nodeValue = next;
    }
    var attrNames = ["title", "aria-label", "placeholder"];
    var els = root.querySelectorAll(
      '[title*="Graph"],[aria-label*="Graph"],[placeholder*="Graph"]'
    );
    for (i = 0; i < els.length; i++) {
      var el = els[i];
      if (el.closest(".ls-block")) continue;
      var a;
      for (a = 0; a < attrNames.length; a++) {
        var name = attrNames[a];
        var v = el.getAttribute(name);
        if (!v || v.indexOf("Graph") === -1) continue;
        var nv = relabelGraphToMonad(v);
        if (nv !== v) el.setAttribute(name, nv);
      }
    }
  }

  var renameScheduled = false;
  function scheduleRenameGraphLabels() {
    if (renameScheduled) return;
    renameScheduled = true;
    requestAnimationFrame(function () {
      renameScheduled = false;
      renameGraphUiLabels();
    });
  }

  function watchGraphLabelDom() {
    var root = document.getElementById("root");
    if (!root) return;
    new MutationObserver(scheduleRenameGraphLabels).observe(root, {
      subtree: true,
      childList: true,
      characterData: true,
    });
  }

  function patchPublishThemeState() {
    var s = window.logseq_state;
    if (typeof s !== "string") return;
    if (!/:ui\/theme\s+"dark"/.test(s)) return;
    window.logseq_state = s.replace(/:ui\/theme\s+"dark"/, ':ui/theme "light"');
  }

  function applyLightDom() {
    var html = document.documentElement;
    var body = document.body;
    if (!html || !body) return;
    html.setAttribute("data-theme", "light");
    html.classList.remove("dark");
    body.classList.remove("dark-theme");
    body.classList.add("white-theme", "light-theme");
  }

  function needsLightFix() {
    var html = document.documentElement;
    var body = document.body;
    if (!html || !body) return false;
    return (
      html.getAttribute("data-theme") !== "light" ||
      html.classList.contains("dark") ||
      body.classList.contains("dark-theme") ||
      !body.classList.contains("light-theme")
    );
  }

  function watchThemeDom() {
    var html = document.documentElement;
    var body = document.body;
    if (!html || !body) return;
    var fix = function () {
      if (needsLightFix()) applyLightDom();
    };
    new MutationObserver(fix).observe(html, {
      attributes: true,
      attributeFilter: ["data-theme", "class"],
    });
    new MutationObserver(fix).observe(body, {
      attributes: true,
      attributeFilter: ["class"],
    });
  }

  patchPublishThemeState();
  applyLightDom();
  watchThemeDom();
  watchGraphLabelDom();
  setTimeout(applyLightDom, 0);
  setTimeout(applyLightDom, 120);
  setTimeout(applyLightDom, 500);
  setTimeout(scheduleRenameGraphLabels, 0);
  setTimeout(scheduleRenameGraphLabels, 300);

  var n = 0;
  var kick = setInterval(function () {
    if (needsLightFix()) applyLightDom();
    renameGraphUiLabels();
    if (++n >= 40) clearInterval(kick);
  }, 250);
})();
