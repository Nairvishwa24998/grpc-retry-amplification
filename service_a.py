from threading import Lock

import grpc

import greeter_pb2_grpc
from Constants import SERVICE_A_PORT, SERVICE_B_PORT, SERVICE_MAX_ATTEMPTS
from helper import serve
from middleware.inbound_interceptor import InboundInterceptor
from middleware.outbound_interceptor import OutboundInterceptor


class ServiceA(greeter_pb2_grpc.GreeterServicer):
    service_name = "Service A"

    def __init__(self, outbound_interceptor):
        # for aggregate calls reaching this service
        self.lock = Lock()
        self.call_count = 0
        channel = grpc.insecure_channel(f"localhost:{SERVICE_B_PORT}")
        self.downstream_channel = grpc.intercept_channel(channel, outbound_interceptor)
        self.downstream_stub =  greeter_pb2_grpc.GreeterStub(self.downstream_channel)

    def SayHello(self, request, context):
        with self.lock:
            self.call_count += 1
            request_count = self.call_count
        print(f"{self.service_name} received request #{request_count}")
        last_error = None
        for attempt_count in range(1, SERVICE_MAX_ATTEMPTS + 1):
            try:
                response = self.downstream_stub.SayHello(request)
                return response
            except grpc.RpcError as error:
                last_error = error
                print(f"{self.service_name}'s attempt {attempt_count} to B failed")
        context.abort(
            last_error.code(),
            # just propagating the error details set by B
            f"Service B failed after retries: {last_error.details()}"
        )

if __name__ == "__main__":
    request_tracker = {}
    # Initiliazing specific inbound and outbound interceptors/middleware
    inbound_interceptor = InboundInterceptor(request_tracker, ServiceA.service_name)
    outbound_interceptor = OutboundInterceptor(request_tracker)
    serve(ServiceA(outbound_interceptor), SERVICE_A_PORT, interceptors=(inbound_interceptor,))
