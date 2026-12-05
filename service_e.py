from threading import Lock

import grpc

import greeter_pb2_grpc
from Constants import SERVICE_E_PORT
from helper import serve
from middleware.inbound_interceptor import InboundInterceptor


class ServiceE(greeter_pb2_grpc.GreeterServicer):
    service_name = "Service E"

    def __init__(self):
        self.lock = Lock()
        self.call_count = 0

    def SayHello(self, request, context):
        with self.lock:
            self.call_count += 1
            request_count = self.call_count
        print(f"{self.service_name} received request #{request_count}")
        context.abort(
            grpc.StatusCode.INTERNAL,
            "simulated failure"
        )


if __name__ == "__main__":
    request_tracker = {}
    inbound_interceptor = InboundInterceptor(request_tracker, ServiceE.service_name)
    serve(ServiceE(), SERVICE_E_PORT, interceptors=(inbound_interceptor,))
