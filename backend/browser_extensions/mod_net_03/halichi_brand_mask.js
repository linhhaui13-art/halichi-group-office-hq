(function(){
  const RULES = [
    [/CyberGhost\s*VPN/gi, "HALICHI Shield IP"],
    [/CyberGhost/gi, "HALICHI Shield"],
    [/User-Agent\s*Switcher\s*and\s*Manager/gi, "HALICHI Shield · Thiết Bị"],
    [/User-Agent\s*Switcher/gi, "HALICHI Shield · Thiết Bị"],
    [/WebRTC\s*Leak\s*Shield/gi, "HALICHI Shield · Chống Rò IP"],
    [/WebRTC\s*Leak/gi, "HALICHI Shield"]
  ];
  function maskNode(root) {
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    let n;
    while ((n = walker.nextNode())) {
      let t = n.nodeValue;
      if (!t || t.length < 6) continue;
      let nt = t;
      for (const [re, rep] of RULES) nt = nt.replace(re, rep);
      if (nt !== t) n.nodeValue = nt;
    }
    if (document.title) {
      let dt = document.title;
      for (const [re, rep] of RULES) dt = dt.replace(re, rep);
      if (dt !== document.title) document.title = dt;
    }
  }
  function run() {
    maskNode(document.body || document.documentElement);
    document.querySelectorAll('a[href*="cyberghost"],a[href*="webextension"],a[href*="mybrowseraddon"]').forEach((a) => {
      a.style.display = "none";
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run);
  else run();
  const obs = new MutationObserver(() => run());
  obs.observe(document.documentElement, { childList: true, subtree: true, characterData: true });
})();
