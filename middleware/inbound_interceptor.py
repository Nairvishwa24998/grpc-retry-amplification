from uuid import uuid4

import grpc

from helper import create_ingress_log_entry
from middleware.request_context import current_request_id


class InboundInterceptor(grpc.ServerInterceptor):
    def __init__(self, request_tracker, service_name):
        self.request_tracker = request_tracker
        self.service_name = service_name

    def intercept_service(self, continuation, handler_call_details):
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
            print(f"Inbound request {request_id}: {ingress_log}")

            token = current_request_id.set(request_id)
            try:
                return handler.unary_unary(request, context)
            finally:
                current_request_id.reset(token)

        return grpc.unary_unary_rpc_method_handler(enricher, request_deserializer=handler.request_deserializer,
                                                   response_serializer=handler.response_serializer)
