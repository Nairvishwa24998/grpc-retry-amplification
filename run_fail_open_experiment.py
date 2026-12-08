from concurrent.futures import ThreadPoolExecutor

import grpc

import greeter_pb2
import greeter_pb2_grpc
from service_a import create_service_a
from service_b import ServiceB


def run_batch(request_count, *, fail_open):
    tracker = {}
    service, inbound = create_service_a(tracker, fail_open=fail_open)
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            server = grpc.server(executor, interceptors=(inbound,))
            greeter_pb2_grpc.add_GreeterServicer_to_server(service, server)
            port = server.add_insecure_port("127.0.0.1:0")
            server.start()
            try:
                with grpc.insecure_channel(f"127.0.0.1:{port}") as channel:
                    stub = greeter_pb2_grpc.GreeterStub(channel)
                    request = greeter_pb2.HelloRequest(name="Alice")
                    for _ in range(request_count):
                        try:
                            stub.SayHello(request, timeout=5)
                        except grpc.RpcError as error:
                            if fail_open or error.code() != grpc.StatusCode.UNAVAILABLE:
                                raise
            finally:
                server.stop(0).wait()
    finally:
        service.downstream_channel.close()

    if len(tracker) != request_count:
        raise RuntimeError("A did not record all inbound requests.")
    for log in tracker.values():
        if len(log.outbound_calls) != 1 or log.failed is None:
            raise RuntimeError("Expected one final outbound outcome per completed request.")
        outbound = log.outbound_calls[0]
        if outbound.service != ServiceB.service_name or not outbound.failed:
            raise RuntimeError("Expected B to fail on every request. Run with B stopped.")
    return sum(log.failed for log in tracker.values()), len(tracker)


if __name__ == "__main__":
    closed = run_batch(9, fail_open=False)
    opened = run_batch(1, fail_open=True)
    both_failed = closed[0] + opened[0]
    b_failed = closed[1] + opened[1]
    print(f"\nA and B both failed: {both_failed}")
    print(f"A's call to B failed: {b_failed}")
    print(f"A failure rate given B failed: {both_failed}/{b_failed} = {both_failed / b_failed:.0%}")
