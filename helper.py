from concurrent import futures
from uuid import uuid4

import grpc

import greeter_pb2_grpc


def get_request_id_from_upstream_metadata(context):
    for key, value in context.invocation_metadata():
        if key == "x-request-id":
            return value
    return str(uuid4())


def serve(servicer, port, service_name):
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    greeter_pb2_grpc.add_GreeterServicer_to_server(
        servicer,
        server
    )

    server.add_insecure_port(f"[::]:{port}")
    server.start()

    print(f"{service_name} listening on port {port}")
    server.wait_for_termination()
