// Next.js middleware: sets the attribution cookies from the server on tagged or referred landings.
// Same rules as scripts/attribution.py. Read req.cookies "ogtm_ft" and "ogtm_lt" in your signup
// route and write signupFields() onto the account (see express.js for that function).
import { NextRequest, NextResponse } from "next/server";

const UTM: Record<string, string> = { utm_source: "s", utm_medium: "m", utm_campaign: "c", utm_content: "ct", utm_term: "t", utm_id: "id" };
const CLICK_IDS = ["gclid", "gbraid", "wbraid", "fbclid", "li_fat_id", "rdt_cid", "twclid", "msclkid", "ttclid"];
const OWN_HOSTS = new Set(["example.com", "www.example.com"]);
const MAX_AGE = 180 * 24 * 3600;

type Touch = Record<string, unknown>;

function encode(t: Touch): string {
  const sorted = Object.fromEntries(Object.entries(t).sort());
  return btoa(unescape(encodeURIComponent(JSON.stringify(sorted)))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function touchFrom(req: NextRequest): Touch | null {
  const q = req.nextUrl.searchParams;
  const t: Touch = {};
  const k: Record<string, string> = {};
  for (const [p, key] of Object.entries(UTM)) { const v = q.get(p); if (v) t[key] = v.trim().toLowerCase().slice(0, 100); }
  for (const p of CLICK_IDS) { const v = q.get(p); if (v) k[p] = v.trim().slice(0, 100); }
  if (Object.keys(k).length) t.k = k;
  if (!t.s) for (const p of ["ref", "via", "source"]) { const v = q.get(p); if (v) { t.s = v.toLowerCase(); t.m = t.m ?? "referral"; break; } }
  const ref = req.headers.get("referer");
  if (ref) {
    const u = new URL(ref);
    if (!OWN_HOSTS.has(u.host)) { t.r = u.origin; if (!t.s) { t.s = u.host.replace(/^www\./, ""); t.m = "referral"; } }
  }
  if (!Object.keys(t).length) return null;
  t.l = req.nextUrl.pathname;
  t.at = new Date().toISOString().slice(0, 19) + "Z";
  return t;
}

// Replace with your consent logic: true where consent was given or is not required.
function consentAllows(req: NextRequest): boolean {
  return req.cookies.get("consent")?.value === "accepted";
}

export function middleware(req: NextRequest) {
  const res = NextResponse.next();
  const touch = touchFrom(req);
  if (!touch || !consentAllows(req)) return res;
  const opts = { path: "/", maxAge: MAX_AGE, sameSite: "lax" as const, httpOnly: true, secure: true, domain: ".example.com" };
  if (!req.cookies.get("ogtm_ft")) res.cookies.set("ogtm_ft", encode(touch), opts);
  res.cookies.set("ogtm_lt", encode(touch), opts);
  return res;
}

export const config = { matcher: ["/((?!_next/|api/|.*\\..*).*)"] };
