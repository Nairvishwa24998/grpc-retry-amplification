from uuid import uuid4

import grpc

from Constants import FAIL_CLOSE_THRESHOLD, FAIL_CLOSE_TRIAL_COUNTS, FAIL_OPEN_THRESHOLD
from helper import create_ingress_log_entry
from middleware.request_context import current_request_id


class InboundInterceptor(grpc.ServerInterceptor):
    def __init__(self, request_tracker, service_name, *, trial_counts=FAIL_CLOSE_TRIAL_COUNTS):
        self.request_tracker = request_tracker
        self.service_name = service_name
        self.trial_counts = trial_counts

    def _error_claim(self, ingress_log):
        claim = "true"
        for call in ingress_log.outbound_calls:
            if not call.failed:
                continue

            edge = (ingress_log.service, ingress_log.procedure, call.service, call.procedure)
            both_failed, downstream_failed = self.trial_counts.get(edge, (0, 0))
            # This call failed, but we have no past failures for this dependency.
            # Mark it unknown and keep checking the other calls
            if downstream_failed == 0:
                claim = None
                continue

            failure_ratio = both_failed / downstream_failed
            # Downsstream is most likely a fail-close so current failure can be attributed to it. So set false for current service
            if failure_ratio >= FAIL_CLOSE_THRESHOLD:
                return "false"
            # We only enter here if failure ratio is less fail_close threshold
            # so bottom check checks if its in between the range where we set unknown like uber
            if failure_ratio > FAIL_OPEN_THRESHOLD:
                claim = None
        return claim

    def intercept_service(self, continuation, handler_call_details):
        # In inbound continuation either invokes the next interceptor in the chain or, if the last interceptor fetches the correspond rpc method handler
        handler = continuation(handler_call_details)
        # Basically if handler is None or if present but not of type unary_unary, so either unary_stream, stream_unary or stream_stream, we just return the handler as is without any interception
        if handler is None or handler.unary_unary is None:
            return handler

        def enricher(request, context):
            ingress_log = create_ingress_log_entry(
                service=self.service_name,
                procedure=handler_call_details.method,
            )
            request_id = uuid4()
            self.request_tracker[request_id] = ingress_log

            token = current_request_id.set(request_id)
            try:
                response = handler.unary_unary(request, context)
            except Exception:
                ingress_log.failed = True
                claim = self._error_claim(ingress_log)
                if claim is not None:
                    context.set_trailing_metadata((("x-error-claim", claim),))
                raise
            else:
                ingress_log.failed = False
                return response
            finally:
                print(f"Inbound request {request_id}: {ingress_log}")
                current_request_id.reset(token)

        return grpc.unary_unary_rpc_method_handler(enricher, request_deserializer=handler.request_deserializer,
                                                   response_serializer=handler.response_serializer)
