from threading import Lock

import grpc

import greeter_pb2_grpc
from Constants import SERVICE_D_PORT, SERVICE_E_PORT
from helper import serve
from middleware.inbound_interceptor import InboundInterceptor
from middleware.outbound_interceptor import OutboundInterceptor
from middleware.retry_interceptor import Retry_Interceptor
from service_e import ServiceE


class ServiceD(greeter_pb2_grpc.GreeterServicer):
    service_name = "Service D"

    def __init__(self, outbound_interceptor, retry_interceptor):
        self.lock = Lock()
        self.call_count = 0
        channel = grpc.insecure_channel(f"localhost:{SERVICE_E_PORT}")
        self.downstream_channel = grpc.intercept_channel(
            channel, outbound_interceptor, retry_interceptor
        )
        self.downstream_stub = greeter_pb2_grpc.GreeterStub(self.downstream_channel)

    def SayHello(self, request, context):
        with self.lock:
            self.call_count += 1
            request_count = self.call_count
        print(f"{self.service_name} received request #{request_count}")
        try:
            return self.downstream_stub.SayHello(request)
        except grpc.RpcError as error:
            context.abort(
                error.code(),
                f"Service E failed after retries: {error.details()}"
            )


if __name__ == "__main__":
    request_tracker = {}
    inbound_interceptor = InboundInterceptor(request_tracker, ServiceD.service_name)
    outbound_interceptor = OutboundInterceptor(request_tracker, ServiceE.service_name)
    retry_interceptor = Retry_Interceptor(down_stream_service_name="E")
    serve(
        ServiceD(outbound_interceptor, retry_interceptor),
        SERVICE_D_PORT,
        interceptors=(inbound_interceptor,),
    )
