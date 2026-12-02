import grpc

from middleware.request_context import current_request_id


class OutboundInterceptor(grpc.UnaryUnaryClientInterceptor):
    def __init__(self, request_tracker):
        self.request_tracker = request_tracker

    def intercept_unary_unary(self, continuation, call_details, request):
        request_id = current_request_id.get()
        print(f"Outbound call {call_details.method} for request {request_id}")
        return continuation(call_details, request)
