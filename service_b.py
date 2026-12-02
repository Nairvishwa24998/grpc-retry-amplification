from threading import Lock

import grpc

import greeter_pb2_grpc
from Constants import SERVICE_B_PORT, SERVICE_C_PORT
from helper import serve


class ServiceB(greeter_pb2_grpc.GreeterServicer):
    service_name = "Service B"

    def __init__(self):
        self.lock = Lock()
        self.call_count = 0
        self.downstream_channel = grpc.insecure_channel(f"localhost:{SERVICE_C_PORT}")
        self.downstream_stub = greeter_pb2_grpc.GreeterStub(self.downstream_channel)

    def SayHello(self, request, context):
        with self.lock:
            self.call_count += 1
            request_count = self.call_count
        print(f"{self.service_name} received request #{request_count}")
        last_error = None
        for attempt_count in range(1, 4):
            try:
                response = self.downstream_stub.SayHello(request)
                return response
            # we just update try count and keep track of last error until we run out attempts for this service
            except grpc.RpcError as error:
                last_error = error
                print(f"{self.service_name}'s attempt {attempt_count} to C failed")

        context.abort(
            last_error.code(),
            f"Service C failed after retries: {last_error.details()}"
        )

if __name__ == "__main__":
    serve(ServiceB(), SERVICE_B_PORT)
