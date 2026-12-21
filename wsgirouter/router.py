"""A small WSGI router: path patterns with {parameters}, method matching, 404 and 405.

Routes are matched in the order they were added, so a literal path can sit in front of a pattern that
would also match it. A path that matches some route but not the method gets 405 with an Allow header,
which is the difference between "wrong URL" and "wrong verb" that clients actually use.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs

REASONS = {
    200: "OK", 201: "Created", 204: "No Content",
    400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed",
}


class NotFound(Exception):
    pass


class MethodNotAllowed(Exception):
    def __init__(self, allowed):
        self.allowed = sorted(set(allowed))
        super().__init__(f"method not allowed; try {', '.join(self.allowed)}")


def _compile(pattern: str):
    if not pattern.startswith("/"):
        raise ValueError("patterns must start with /")
    pieces = []
    names = []
    for part in re.split(r"(\{[A-Za-z_][A-Za-z0-9_]*\})", pattern):
        if part.startswith("{") and part.endswith("}"):
            name = part[1:-1]
            if name in names:
                raise ValueError(f"duplicate parameter {name!r}")
            names.append(name)
            pieces.append(f"(?P<{name}>[^/]+)")
        else:
            pieces.append(re.escape(part))
    return re.compile("^" + "".join(pieces) + "$"), names


class Router:
    def __init__(self):
        self.routes = []

    def add(self, method: str, pattern: str, handler):
        compiled, names = _compile(pattern)
        self.routes.append((method.upper(), compiled, names, handler, pattern))
        return handler

    def route(self, method: str, pattern: str):
        def register(handler):
            self.add(method, pattern, handler)
            return handler
        return register

    def match(self, method: str, path: str):
        """Return (handler, params). Raises NotFound or MethodNotAllowed."""
        allowed = []
        for route_method, compiled, names, handler, _ in self.routes:
            found = compiled.match(path)
            if not found:
                continue
            if route_method != method.upper():
                allowed.append(route_method)
                continue
            return handler, found.groupdict()
        if allowed:
            raise MethodNotAllowed(allowed)
        raise NotFound(path)

    def dispatch(self, environ):
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = environ.get("PATH_INFO") or "/"
        query = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True)
        try:
            handler, params = self.match(method, path)
        except NotFound:
            return 404, {"Content-Type": "text/plain; charset=utf-8"}, f"no route for {path}"
        except MethodNotAllowed as exc:
            return (405, {"Content-Type": "text/plain; charset=utf-8", "Allow": ", ".join(exc.allowed)},
                    str(exc))
        result = handler({"method": method, "path": path, "params": params, "query": query})
        if isinstance(result, tuple) and len(result) == 2:
            status, body = result
            return status, {"Content-Type": "text/plain; charset=utf-8"}, body
        return 200, {"Content-Type": "text/plain; charset=utf-8"}, result

    def __call__(self, environ, start_response):
        status, headers, body = self.dispatch(environ)
        payload = body.encode("utf-8") if isinstance(body, str) else body
        headers = dict(headers)
        headers["Content-Length"] = str(len(payload))
        start_response(f"{status} {REASONS.get(status, 'Unknown')}", list(headers.items()))
        return [payload]
