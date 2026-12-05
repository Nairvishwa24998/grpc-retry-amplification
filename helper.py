from concurrent import futures

import grpc

import greeter_pb2_grpc
from ingress_egress import IngressLog, EgressLog


def serve(servicer, port, interceptors=()):
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        interceptors=interceptors
    )

    greeter_pb2_grpc.add_GreeterServicer_to_server(
        servicer,
        server
    )

    server.add_insecure_port(f"[::]:{port}")
    server.start()

    print(f"{servicer.service_name} listening on port {port}")
    server.wait_for_termination()


def create_ingress_log_entry(service, procedure):
    return IngressLog(
        service=service,
        procedure=procedure
    )


def create_egress_log_entry(service, procedure, failed):
    return EgressLog(
        service=service,
        procedure=procedure,
        failed=failed
    )
