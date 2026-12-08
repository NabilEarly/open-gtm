#!/usr/bin/env python3
"""Source capture at signup: first and last touch, click ids, OAuth state, account fields.

A dependency-free reference you can import into a Python app, or port. The snippets in
templates/snippets/ follow the same rules.
"""
import base64
import datetime as dt
import json
import secrets
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlparse

UTM = ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "utm_id"]
CLICK_IDS = ["gclid", "gbraid", "wbraid", "fbclid", "li_fat_id", "rdt_cid", "twclid", "msclkid", "ttclid"]
FALLBACK = ["ref", "via", "source"]
FT, LT = "ogtm_ft", "ogtm_lt"
MAX_AGE = 180 * 24 * 3600
MAX_VALUE = 100
KEYS = {"utm_source": "s", "utm_medium": "m", "utm_campaign": "c", "utm_content": "ct", "utm_term": "t", "utm_id": "id"}
REFERRER_SOURCES = {
    "news.ycombinator.com": ("hackernews", "social"), "www.producthunt.com": ("producthunt", "referral"),
    "chatgpt.com": ("chatgpt.com", "ai-assistant"), "chat.openai.com": ("chatgpt.com", "ai-assistant"),
    "claude.ai": ("claude.ai", "ai-assistant"), "www.perplexity.ai": ("perplexity", "ai-assistant"),
    "perplexity.ai": ("perplexity", "ai-assistant"), "gemini.google.com": ("gemini", "ai-assistant"),
    "copilot.microsoft.com": ("copilot", "ai-assistant"), "www.linkedin.com": ("linkedin", "social"),
    "lnkd.in": ("linkedin", "social"), "t.co": ("x", "social"), "x.com": ("x", "social"),
    "www.reddit.com": ("reddit", "social"), "www.google.com": ("google", "organic"), "www.bing.com": ("bing", "organic"),
    "duckduckgo.com": ("duckduckgo", "organic"), "search.brave.com": ("brave", "organic"),
}


def _clean(v):
    return (v or "").strip()[:MAX_VALUE]


def touch_from_request(url, referrer="", now=None, own_hosts=()):
    """The touch this landing represents, or None for a direct or internal visit."""
    parts = urlparse(url)
    q = {k: v[0] for k, v in parse_qs(parts.query).items() if v}
    touch = {KEYS[k]: _clean(q[k]).lower() for k in UTM if q.get(k)}
    clicks = {k: _clean(q[k]) for k in CLICK_IDS if q.get(k)}
    if clicks:
        touch["k"] = clicks
    if "s" not in touch:
        for k in FALLBACK:
            if q.get(k):
                touch["s"] = _clean(q[k]).lower()
                touch.setdefault("m", "referral")
                break
    ref_host = urlparse(referrer).netloc.lower() if referrer else ""
    if ref_host and ref_host not in own_hosts:
        touch["r"] = f"{urlparse(referrer).scheme}://{ref_host}"
        if "s" not in touch:
            source, medium = REFERRER_SOURCES.get(ref_host, (ref_host.removeprefix("www."), "referral"))
            touch["s"], touch["m"] = source, medium
    if not touch:
        return None
    touch["l"] = parts.path or "/"
    touch["at"] = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return touch


def merge(first, last, new):
    """First touch is never overwritten. Last touch moves only on a new tagged or referred visit."""
    if new is None:
        return first, last
    return (first or new), new


def encode(touch):
    raw = json.dumps(touch, separators=(",", ":"), sort_keys=True).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode(value):
    if not value:
        return None
    try:
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except (ValueError, json.JSONDecodeError):
        return None


def read_cookies(cookie_header):
    jar = SimpleCookie()
    try:
        jar.load(cookie_header or "")
    except Exception:
        return None, None
    return decode(jar[FT].value) if FT in jar else None, decode(jar[LT].value) if LT in jar else None


def cookie_headers(first, last, domain=None, secure=True):
    """Set-Cookie headers, set by the server so browsers keep them longer than script-written storage."""
    out = []
    for name, touch in ((FT, first), (LT, last)):
        if not touch:
            continue
        parts = [f"{name}={encode(touch)}", "Path=/", f"Max-Age={MAX_AGE}", "SameSite=Lax", "HttpOnly"]
        if domain:
            parts.append(f"Domain={domain}")
        if secure:
            parts.append("Secure")
        out.append(("Set-Cookie", "; ".join(parts)))
    return out


def new_attribution_id():
    return secrets.token_urlsafe(9)


def oauth_state(csrf, attribution_id):
    return f"{csrf}.{attribution_id}"


def parse_oauth_state(state):
    csrf, _, attribution_id = (state or "").partition(".")
    return csrf, attribution_id or None


def signup_fields(first, last, signup_method, oauth_client=None, self_reported=None, consent=None):
    """Columns to write on the user and the account, in the same transaction that creates them."""
    def flat(prefix, t):
        t = t or {}
        return {
            f"{prefix}_source": t.get("s", ""), f"{prefix}_medium": t.get("m", ""), f"{prefix}_campaign": t.get("c", ""),
            f"{prefix}_content": t.get("ct", ""), f"{prefix}_term": t.get("t", ""), f"{prefix}_referrer": t.get("r", ""),
            f"{prefix}_landing": t.get("l", ""), f"{prefix}_at": t.get("at", ""),
        }
    fields = {**flat("ft", first), **flat("lt", last)}
    clicks = {}
    for t in (first, last):
        clicks.update((t or {}).get("k", {}))
    fields["click_ids"] = json.dumps(clicks, sort_keys=True) if clicks else ""
    fields["signup_method"] = signup_method
    fields["oauth_client"] = json.dumps(oauth_client, sort_keys=True) if oauth_client else ""
    fields["self_reported"] = (self_reported or "").strip()[:500]
    fields["consent_state_at_signup"] = consent or ""
    return fields


class AttributionMiddleware:
    """WSGI middleware: reads the landing, updates the two cookies when consent allows, and exposes
    environ['ogtm.first'] and environ['ogtm.last'] to the app. consent(environ) returns True, False or None."""

    def __init__(self, app, domain=None, own_hosts=(), consent=lambda environ: True, secure=True):
        self.app, self.domain, self.own_hosts, self.consent, self.secure = app, domain, set(own_hosts), consent, secure

    def __call__(self, environ, start_response):
        first, last = read_cookies(environ.get("HTTP_COOKIE", ""))
        url = environ.get("PATH_INFO", "/") + ("?" + environ["QUERY_STRING"] if environ.get("QUERY_STRING") else "")
        new = touch_from_request(url, environ.get("HTTP_REFERER", ""), own_hosts=self.own_hosts)
        first, last = merge(first, last, new)
        environ["ogtm.first"], environ["ogtm.last"], environ["ogtm.new"] = first, last, new
        allowed = self.consent(environ)

        def start(status, headers, exc_info=None):
            if allowed and new is not None:
                headers = list(headers) + cookie_headers(first, last, self.domain, self.secure)
            return start_response(status, headers, exc_info)

        return self.app(environ, start)
