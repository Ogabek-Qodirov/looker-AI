import uuid


class RequestIDMiddleware:
    """Attach X-Request-ID to every request/response (used later for tracing)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        rid = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4().hex[:16]}"
        request.request_id = rid
        response = self.get_response(request)
        response["X-Request-ID"] = rid
        return response
