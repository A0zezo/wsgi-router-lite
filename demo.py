"""Dispatch requests through a small router and show what each answer looks like."""
from wsgirouter import Router

router = Router()


@router.route("GET", "/health")
def health(request):
    return "ok"


@router.route("GET", "/items")
def list_items(request):
    return "list of items"


@router.route("POST", "/items")
def create_item(request):
    return 201, "created"


@router.route("GET", "/items/{item_id}")
def get_item(request):
    query = request["query"].get("fields", ["all"])[0]
    return f"item {request['params']['item_id']}, fields={query}"


def call(method, path, query=""):
    environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query}
    status, headers, body = router.dispatch(environ)
    allow = f"  Allow: {headers['Allow']}" if "Allow" in headers else ""
    print(f"{method:6} {path:22} {query:16} -> {status}  {body}{allow}")


print("routes: GET /health, GET /items, POST /items, GET /items/{item_id}")
print()
call("GET", "/health")
call("GET", "/items")
call("GET", "/items/42")
call("GET", "/items/42", "fields=name")
call("POST", "/items")
call("DELETE", "/items/42")
call("DELETE", "/items")
call("GET", "/missing")
call("GET", "/health/")
