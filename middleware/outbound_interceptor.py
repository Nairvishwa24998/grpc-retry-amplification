import grpc

from helper import create_egress_log_entry
from middleware.request_context import current_request_id


class OutboundInterceptor(grpc.UnaryUnaryClientInterceptor):
    def __init__(self, request_tracker, service_name):
        self.request_tracker = request_tracker
        self.service_name = service_name

    def intercept_unary_unary(self, continuation, call_details, request):
        request_id = current_request_id.get()
        # In outbound continuation points to next step and runs. Similar to a .next but a function call invocation. Doesnt move it forward just
        # runs the next step. If you run 10 times it will run the same thng 10 times
        outcome = continuation(call_details, request)
        if request_id is not None and request_id in self.request_tracker:
            ingress_log = self.request_tracker[request_id]
            print(f"Outbound request {request_id}: {ingress_log}")
            eggress_log = create_egress_log_entry(service=self.service_name, procedure=call_details.method,
                                                  failed=outcome.code() != grpc.StatusCode.OK)
            ingress_log.outbound_calls.append(eggress_log)
            print(ingress_log)
        return outcome
