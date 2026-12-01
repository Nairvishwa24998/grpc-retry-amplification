import grpc

import greeter_pb2_grpc
from helper import serve, get_request_id_from_upstream_metadata


class ServiceB(greeter_pb2_grpc.GreeterServicer):
    def __init__(self):
        self.call_count = 0
        self.downstream_channel = grpc.insecure_channel("localhost:50053")
        self.downstream_stub = greeter_pb2_grpc.GreeterStub(self.downstream_channel)

    def SayHello(self, request, context):
        self.call_count += 1
        request_id = get_request_id_from_upstream_metadata(context)
        print(
            f"Service B received request #{self.call_count}, "
            f"request_id={request_id}"
        )
        outgoing_metadata = [("x-request-id", request_id)]
        last_error = None
        for attempt_count in range(1, 4):
            try:
                response = self.downstream_stub.SayHello(request, metadata=outgoing_metadata)
                return response
            # we just update try count and keep track of last error until we run out attempts for this service
            except grpc.RpcError as error:
                last_error = error
                print(f"Service B's attempt {attempt_count} to C failed")

        context.abort(
            last_error.code(),
            f"Service C failed after retries: {last_error.details()}"
        )

if __name__ == "__main__":
    serve(ServiceB(), 50052,"Service B")
