// Browser side of source capture, for single-page apps and for visitors who declined storage.
// The server sets the attribution cookies when consent allows; this script never stores anything.
// It keeps the landing's touch in memory and adds it to signup forms and signup links, so the
// source still reaches the account. Include it on every page, before your router starts.
(function () {
  var UTM = { utm_source: "s", utm_medium: "m", utm_campaign: "c", utm_content: "ct", utm_term: "t", utm_id: "id" };
  var CLICK_IDS = ["gclid", "gbraid", "wbraid", "fbclid", "li_fat_id", "rdt_cid", "twclid", "msclkid", "ttclid"];
  var FALLBACK = ["ref", "via", "source"];
  var SIGNUP = /\/(signup|sign-up|register|book|demo|auth\/)/;

  function touchFrom(url, referrer) {
    var q = new URL(url).searchParams, t = {}, k = {};
    Object.keys(UTM).forEach(function (p) { if (q.get(p)) t[UTM[p]] = q.get(p).trim().toLowerCase().slice(0, 100); });
    CLICK_IDS.forEach(function (p) { if (q.get(p)) k[p] = q.get(p).trim().slice(0, 100); });
    if (Object.keys(k).length) t.k = k;
    if (!t.s) FALLBACK.some(function (p) { if (q.get(p)) { t.s = q.get(p).toLowerCase(); t.m = t.m || "referral"; return true; } });
    if (referrer) {
      var r = new URL(referrer);
      if (r.host !== location.host) {
        t.r = r.protocol + "//" + r.host;
        if (!t.s) { t.s = r.host.replace(/^www\./, ""); t.m = "referral"; }
      }
    }
    if (!Object.keys(t).length) return null;
    t.l = new URL(url).pathname;
    t.at = new Date().toISOString().slice(0, 19) + "Z";
    return t;
  }

  function encode(t) {
    var sorted = {};
    Object.keys(t).sort().forEach(function (k) { sorted[k] = t[k]; });
    return btoa(unescape(encodeURIComponent(JSON.stringify(sorted)))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  var touch = touchFrom(location.href, document.referrer);
  if (!touch) return;
  var value = encode(touch);
  window.ogtmTouch = touch;

  function decorate(root) {
    (root.querySelectorAll ? root : document).querySelectorAll("form").forEach(function (f) {
      if (!SIGNUP.test(f.getAttribute("action") || location.pathname) && !f.hasAttribute("data-ogtm")) return;
      if (f.querySelector('input[name="ogtm"]')) return;
      var i = document.createElement("input");
      i.type = "hidden"; i.name = "ogtm"; i.value = value;
      f.appendChild(i);
    });
    (root.querySelectorAll ? root : document).querySelectorAll("a[href]").forEach(function (a) {
      var u = new URL(a.href, location.href);
      if (u.host !== location.host || !SIGNUP.test(u.pathname) || u.searchParams.has("ogtm")) return;
      u.searchParams.set("ogtm", value);
      a.href = u.toString();
    });
  }

  document.addEventListener("DOMContentLoaded", function () { decorate(document); });
  new MutationObserver(function (records) {
    records.forEach(function (r) { r.addedNodes.forEach(function (n) { if (n.nodeType === 1) decorate(n.parentNode || n); }); });
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
