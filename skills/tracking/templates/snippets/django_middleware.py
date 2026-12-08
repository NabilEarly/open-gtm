# Django: copy scripts/attribution.py into your project as attribution.py, then add
# "yourapp.middleware.AttributionMiddleware" to MIDDLEWARE after the session middleware.
from attribution import cookie_headers, merge, read_cookies, touch_from_request

OWN_HOSTS = {"example.com", "www.example.com"}
COOKIE_DOMAIN = ".example.com"


def consent_allows(request):
    return request.COOKIES.get("consent") == "accepted"


class AttributionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        first, last = read_cookies(request.META.get("HTTP_COOKIE", ""))
        new = touch_from_request(request.get_full_path(), request.META.get("HTTP_REFERER", ""), own_hosts=OWN_HOSTS) if request.method == "GET" else None
        first, last = merge(first, last, new)
        request.ogtm_first, request.ogtm_last = first, last
        response = self.get_response(request)
        if new is not None and consent_allows(request):
            for _, value in cookie_headers(first, last, COOKIE_DOMAIN):
                name, _, rest = value.partition("=")
                response.cookies[name] = rest.split(";", 1)[0]
                response.cookies[name].update({"domain": COOKIE_DOMAIN, "path": "/", "max-age": 180 * 24 * 3600,
                                               "samesite": "Lax", "httponly": True, "secure": True})
        return response

# At signup, inside the transaction that creates the user and account:
#   from attribution import signup_fields, decode
#   carried = decode(request.POST.get("ogtm", ""))
#   fields = signup_fields(request.ogtm_first or carried, request.ogtm_last or carried, "email",
#                          self_reported=request.POST.get("heard"), consent=consent_state)
