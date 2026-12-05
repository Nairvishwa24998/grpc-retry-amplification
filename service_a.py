from threading import Lock

import grpc

import greeter_pb2_grpc
from Constants import SERVICE_A_PORT, SERVICE_B_PORT
from helper import serve
from middleware.inbound_interceptor import InboundInterceptor
from middleware.outbound_interceptor import OutboundInterceptor
from middleware.retry_interceptor import Retry_Interceptor
from service_b import ServiceB


class ServiceA(greeter_pb2_grpc.GreeterServicer):
    service_name = "Service A"

    def __init__(self, outbound_interceptor, retry_interceptor = None):
        # for aggregate calls reaching this service
        self.lock = Lock()
        self.call_count = 0
        channel = grpc.insecure_channel(f"localhost:{SERVICE_B_PORT}")
        interceptors_list = [outbound_interceptor]
        if retry_interceptor is not None:
            interceptors_list.append(retry_interceptor)
        self.downstream_channel = grpc.intercept_channel(channel, *interceptors_list)
        self.downstream_stub =  greeter_pb2_grpc.GreeterStub(self.downstream_channel)

    def SayHello(self, request, context):
        with self.lock:
            self.call_count += 1
            request_count = self.call_count
        print(f"{self.service_name} received request #{request_count}")
        try:
            response = self.downstream_stub.SayHello(request)
            return response
        except grpc.RpcError as error:
            context.abort(
                error.code(),
                # just propagating the error details set by B
                f"Service B failed after retries: {error.details()}"
            )

if __name__ == "__main__":
    request_tracker = {}
    # Initiliazing specific inbound and outbound interceptors/middleware
    inbound_interceptor = InboundInterceptor(request_tracker, ServiceA.service_name)
    outbound_interceptor = OutboundInterceptor(request_tracker, ServiceB.service_name)
    retry_interceptor = Retry_Interceptor(down_stream_service_name="B")
    serve(ServiceA(outbound_interceptor, retry_interceptor), SERVICE_A_PORT, interceptors=(inbound_interceptor,))
