import pytest

from wsgirouter import MethodNotAllowed, NotFound, Router


def make_router():
    router = Router()

    @router.route("GET", "/health")
    def health(request):
        return "ok"

    @router.route("GET", "/items/{item_id}")
    def get_item(request):
        return f"item {request['params']['item_id']} q={request['query'].get('q', [''])[0]}"

    @router.route("POST", "/items")
    def create_item(request):
        return 201, "created"

    @router.route("GET", "/items")
    def list_items(request):
        return "list"

    return router


def environ(method, path, query=""):
    return {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query}


def test_parameter_extraction():
    handler, params = make_router().match("GET", "/items/42")
    assert params == {"item_id": "42"}


def test_literal_route_wins_over_pattern():
    status, _, body = make_router().dispatch(environ("GET", "/items"))
    assert (status, body) == (200, "list")


def test_query_string_reaches_the_handler():
    status, _, body = make_router().dispatch(environ("GET", "/items/7", "q=shoes"))
    assert status == 200 and "q=shoes" in body


def test_unknown_path_is_404():
    status, headers, body = make_router().dispatch(environ("GET", "/nope"))
    assert status == 404 and "no route" in body


def test_wrong_method_is_405_with_allow_header():
    router = make_router()
    status, headers, _ = router.dispatch(environ("DELETE", "/items/7"))
    assert status == 405
    assert headers["Allow"] == "GET"
    status, headers, _ = router.dispatch(environ("DELETE", "/items"))
    assert status == 405 and headers["Allow"] == "GET, POST"


def test_handler_can_set_the_status():
    status, _, body = make_router().dispatch(environ("POST", "/items"))
    assert (status, body) == (201, "created")


def test_wsgi_call_produces_bytes_and_status():
    captured = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)

    body = b"".join(make_router()(environ("GET", "/health"), start_response))
    assert body == b"ok"
    assert captured["status"].startswith("200")
    assert captured["headers"]["Content-Length"] == "2"


def test_trailing_slash_is_a_different_path():
    status, _, _ = make_router().dispatch(environ("GET", "/health/"))
    assert status == 404


def test_validation():
    with pytest.raises(ValueError):
        Router().add("GET", "no-slash", lambda request: "")
    with pytest.raises(ValueError):
        Router().add("GET", "/x/{a}/{a}", lambda request: "")
    with pytest.raises(NotFound):
        make_router().match("GET", "/missing")
    with pytest.raises(MethodNotAllowed):
        make_router().match("PUT", "/health")
