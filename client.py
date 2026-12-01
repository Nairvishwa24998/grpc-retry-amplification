from uuid import uuid4

import grpc

import greeter_pb2
import greeter_pb2_grpc
from Constants import CLIENT_MAX_ATTEMPTS

with grpc.insecure_channel("localhost:50051") as channel:
    stub = greeter_pb2_grpc.GreeterStub(channel)
    request_id = str(uuid4())
    metadata = [("x-request-id", request_id)]
    request = greeter_pb2.HelloRequest(name="Alice")
    for attempt_count in range(1, CLIENT_MAX_ATTEMPTS + 1):
        try:
            response = stub.SayHello(request, metadata=metadata)
            print(response.message)
            # coz stop retrying if it succeeds
            break
        except grpc.RpcError as error:
            print("RPC failed")
            print("Status:", error.code())
            print("Details:", error.details())