from concurrent import futures

import grpc

import greeter_pb2
import greeter_pb2_grpc
from Constants import SERVICE_A_PORT

call_count = 0


class GreeterService(greeter_pb2_grpc.GreeterServicer):
    def SayHello(self, request, context):
        # This is the implemented Hello method
        # return greeter_pb2.HelloReply(
        #     message=f"Hello, {request.name}!"
        # )
        # This is a deliberate error for testing
        global call_count
        call_count += 1
        print(f"SayHello received: request #{call_count}")
        context.abort(
            grpc.StatusCode.INTERNAL,
            "simulated failure"
        )


server = grpc.server(
    futures.ThreadPoolExecutor(max_workers=10)
)

greeter_pb2_grpc.add_GreeterServicer_to_server(
    GreeterService(),
    server
)

server.add_insecure_port(f"[::]:{SERVICE_A_PORT}")
server.start()

print(f"Server listening on port {SERVICE_A_PORT}")

server.wait_for_termination()
