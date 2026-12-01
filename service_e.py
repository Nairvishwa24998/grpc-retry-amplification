import grpc

import greeter_pb2_grpc
from helper import serve, get_request_id_from_upstream_metadata


class ServiceE(greeter_pb2_grpc.GreeterServicer):
    def __init__(self):
        self.call_count = 0

    def SayHello(self, request, context):
        self.call_count += 1
        request_id = get_request_id_from_upstream_metadata(context)
        print(f"Service E received request #{self.call_count}, request_id={request_id}")
        context.abort(
            grpc.StatusCode.INTERNAL,
            "simulated failure"
        )


if __name__ == "__main__":
    serve(ServiceE(), 50055,"Service E")
