import grpc

import greeter_pb2_grpc
from Constants import SERVICE_MAX_ATTEMPTS
from helper import serve, get_request_id_from_upstream_metadata


class ServiceA(greeter_pb2_grpc.GreeterServicer):
    def __init__(self):
        # for aggregate calls reaching this service
        self.call_count = 0
        self.downstream_channel = grpc.insecure_channel("localhost:50052")
        self.downstream_stub =  greeter_pb2_grpc.GreeterStub(self.downstream_channel)

    def SayHello(self, request, context):
        self.call_count += 1
        request_id = get_request_id_from_upstream_metadata(context)
        print(
            f"Service A received request #{self.call_count}, "
            f"request_id={request_id}"
        )
        outgoing_metadata = [("x-request-id", request_id)]
        last_error = None
        for attempt_count in range(1, SERVICE_MAX_ATTEMPTS + 1):
            try:
                response = self.downstream_stub.SayHello(request, metadata = outgoing_metadata)
                return response
            except grpc.RpcError as error:
                last_error = error
                print(f"Service A's attempt {attempt_count} to B failed")
        context.abort(
            last_error.code(),
            # just propagating the error details set by B
            f"Service B failed after retries: {last_error.details()}"
        )

if __name__ == "__main__":
    serve(ServiceA(), 50051,"Service A")
