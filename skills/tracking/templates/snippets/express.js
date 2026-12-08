// Express: attribution cookies, the /go/ redirect handler, and the fields to write at signup.
// Same rules as scripts/attribution.py. Needs cookie-parser.
const crypto = require("crypto");
const fs = require("fs");

const UTM = { utm_source: "s", utm_medium: "m", utm_campaign: "c", utm_content: "ct", utm_term: "t", utm_id: "id" };
const CLICK_IDS = ["gclid", "gbraid", "wbraid", "fbclid", "li_fat_id", "rdt_cid", "twclid", "msclkid", "ttclid"];
const OWN_HOSTS = new Set(["example.com", "www.example.com", "app.example.com"]);
const COOKIE = { domain: ".example.com", path: "/", maxAge: 180 * 24 * 3600 * 1000, sameSite: "lax", httpOnly: true, secure: true };

const encode = (t) => Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(t).sort()))).toString("base64url");
const decode = (v) => { try { return v ? JSON.parse(Buffer.from(v, "base64url").toString()) : null; } catch { return null; } };

function touchFrom(req) {
  const t = {}, k = {};
  for (const [p, key] of Object.entries(UTM)) if (req.query[p]) t[key] = String(req.query[p]).trim().toLowerCase().slice(0, 100);
  for (const p of CLICK_IDS) if (req.query[p]) k[p] = String(req.query[p]).trim().slice(0, 100);
  if (Object.keys(k).length) t.k = k;
  if (!t.s) for (const p of ["ref", "via", "source"]) if (req.query[p]) { t.s = String(req.query[p]).toLowerCase(); t.m = t.m || "referral"; break; }
  const ref = req.get("referer");
  if (ref) {
    const host = new URL(ref).host.toLowerCase();
    if (!OWN_HOSTS.has(host)) { t.r = new URL(ref).origin; if (!t.s) { t.s = host.replace(/^www\./, ""); t.m = "referral"; } }
  }
  if (!Object.keys(t).length) return null;
  t.l = req.path;
  t.at = new Date().toISOString().slice(0, 19) + "Z";
  return t;
}

// consentAllows(req) is yours: true where consent was given or is not required.
function attribution(consentAllows) {
  return (req, res, next) => {
    let first = decode(req.cookies.ogtm_ft), last = decode(req.cookies.ogtm_lt);
    const touch = req.method === "GET" ? touchFrom(req) : null;
    if (touch) { first = first || touch; last = touch; }
    req.ogtm = { first, last };
    if (touch && consentAllows(req)) {
      res.cookie("ogtm_ft", encode(first), COOKIE);
      res.cookie("ogtm_lt", encode(last), COOKIE);
    }
    next();
  };
}

// /go/<slug>: clean link in the post, tags appended here, click counted without a cookie.
// go.json comes from `utm.py export-go`.
const GO = JSON.parse(fs.readFileSync("gtm/tracking/go.json", "utf8"));
function goHandler(req, res) {
  const target = GO[req.params.slug];
  fs.appendFile("logs/go-clicks.log", JSON.stringify({ slug: req.params.slug, at: new Date().toISOString(), ref: req.get("referer") ? new URL(req.get("referer")).host : "" }) + "\n", () => {});
  res.redirect(302, target || "/");
}

// Before redirecting to Google or GitHub: keep the touch server-side and carry its id in `state`.
const pending = new Map(); // use your database or cache in production, with a short expiry
function oauthState(req, csrf) {
  const id = crypto.randomBytes(9).toString("base64url");
  const carried = decode(req.query.ogtm);
  pending.set(id, { first: req.ogtm.first || carried, last: req.ogtm.last || carried });
  return `${csrf}.${id}`;
}
function attributionFromState(state) {
  const [csrf, id] = String(state || "").split(".");
  const found = pending.get(id) || {};
  pending.delete(id);
  return { csrf, ...found };
}

// Write these on the user and the account in the same transaction that creates them.
function signupFields(first, last, signupMethod, { oauthClient, selfReported, consent } = {}) {
  const flat = (p, t = {}) => ({ [`${p}_source`]: t.s || "", [`${p}_medium`]: t.m || "", [`${p}_campaign`]: t.c || "",
    [`${p}_content`]: t.ct || "", [`${p}_term`]: t.t || "", [`${p}_referrer`]: t.r || "", [`${p}_landing`]: t.l || "", [`${p}_at`]: t.at || "" });
  const clicks = { ...(first || {}).k, ...(last || {}).k };
  return { ...flat("ft", first || {}), ...flat("lt", last || {}), click_ids: Object.keys(clicks).length ? JSON.stringify(clicks) : "",
    signup_method: signupMethod, oauth_client: oauthClient ? JSON.stringify(oauthClient) : "",
    self_reported: (selfReported || "").trim().slice(0, 500), consent_state_at_signup: consent || "" };
}

module.exports = { attribution, goHandler, oauthState, attributionFromState, signupFields, decode };

// app.use(require("cookie-parser")());
// app.use(attribution((req) => req.cookies.consent === "accepted" || !visitorNeedsConsent(req)));
// app.get("/go/:slug", goHandler);
