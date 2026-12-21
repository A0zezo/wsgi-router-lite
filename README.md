# wsgi-router-lite

A small WSGI router: path patterns with `{parameters}`, method matching, 404 for an unknown path and 405 with an `Allow` header for a known path with the wrong method. No framework, no dependencies, about a hundred lines.

## Layout

```
wsgirouter/router.py   Router, NotFound, MethodNotAllowed
tests/test_router.py   9 tests
demo.py                the run below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
routes: GET /health, GET /items, POST /items, GET /items/{item_id}

GET    /health                                 -> 200  ok
GET    /items                                  -> 200  list of items
GET    /items/42                               -> 200  item 42, fields=all
GET    /items/42              fields=name      -> 200  item 42, fields=name
POST   /items                                  -> 201  created
DELETE /items/42                               -> 405  method not allowed; try GET  Allow: GET
DELETE /items                                  -> 405  method not allowed; try GET, POST  Allow: GET, POST
GET    /missing                                -> 404  no route for /missing
GET    /health/                                -> 404  no route for /health/
```

`python -m pytest -q`:

```
.........                                                                [100%]
9 passed in 0.01s
```

## What the numbers say

- Nine requests show the whole surface: 200 for matches, 201 from a handler that sets its own status, 405 with `Allow: GET` and `Allow: GET, POST`, and 404 for an unknown path.
- Path parameters arrive as strings, so `/items/42` reaches the handler as `{'item_id': '42'}`.
- Query strings are parsed once and handed to the handler; `?fields=name` reaches it without the handler touching `environ`.
- A trailing slash is a different path: `/health/` is 404, not a redirect. That is a choice, and it is the one that avoids surprising redirects on POST.

## Limits

- Routes are matched in a linear scan. Fine for tens of routes, wrong for thousands.
- Every parameter is a string. There are no int or path converters, so validation is the handler's job.
- Handler exceptions propagate. There is no error boundary, no logging and no middleware chain.
- No automatic HEAD or OPTIONS handling, and no CORS.
- Only `PATH_INFO` and `QUERY_STRING` are read from the environ; request bodies are untouched.
