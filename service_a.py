import argparse
from threading import Lock

import grpc

import greeter_pb2
import greeter_pb2_grpc
from Constants import FAIL_CLOSE_TRIAL_COUNTS, FAIL_OPEN_TRIAL_COUNTS, SERVICE_A_PORT, SERVICE_B_PORT
from helper import serve
from middleware.inbound_interceptor import InboundInterceptor
from middleware.outbound_interceptor import OutboundInterceptor
from middleware.retry_interceptor import Retry_Interceptor
from service_b import ServiceB


class ServiceA(greeter_pb2_grpc.GreeterServicer):
    service_name = "Service A"

    def __init__(self, outbound_interceptor, retry_interceptor=None, *, fail_open=False):
        # for aggregate calls reaching this service
        self.lock = Lock()
        self.call_count = 0
        channel = grpc.insecure_channel(f"localhost:{SERVICE_B_PORT}")
        interceptors_list = [outbound_interceptor]
        if retry_interceptor is not None:
            interceptors_list.append(retry_interceptor)
        self.downstream_channel = grpc.intercept_channel(channel, *interceptors_list)
        self.downstream_stub =  greeter_pb2_grpc.GreeterStub(self.downstream_channel)
        self.fail_open = fail_open

    def SayHello(self, request, context):
        with self.lock:
            self.call_count += 1
            request_count = self.call_count
        print(f"{self.service_name} received request #{request_count}")
        try:
            response = self.downstream_stub.SayHello(request)
            return response
        except grpc.RpcError as error:
            if self.fail_open:
                print(f"Service B failed after retries: {error.details()}. Returning fallback response.")
                # Return a fallback response instead of aborting
                return greeter_pb2.HelloReply(message="Fallback response from Service A")
            else:
                context.abort(
                    error.code(),
                    # just propagating the error details set by B
                    f"Service B failed after retries: {error.details()}"
                )

def create_service_a(request_tracker, *, fail_open=False):
    trial_counts = FAIL_OPEN_TRIAL_COUNTS if fail_open else FAIL_CLOSE_TRIAL_COUNTS
    inbound = InboundInterceptor(request_tracker, ServiceA.service_name, trial_counts=trial_counts)
    outbound = OutboundInterceptor(request_tracker, ServiceB.service_name)
    retry = Retry_Interceptor(down_stream_service_name="B")
    return ServiceA(outbound, retry, fail_open=fail_open), inbound


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Service A.")
    parser.add_argument(
        "--fail-open",
        action="store_true",
        help="Return a fallback reply if Service B fails after retries.",
    )
    args = parser.parse_args()

    service, inbound_interceptor = create_service_a({}, fail_open=args.fail_open)
    serve(service, SERVICE_A_PORT, interceptors=(inbound_interceptor,))
