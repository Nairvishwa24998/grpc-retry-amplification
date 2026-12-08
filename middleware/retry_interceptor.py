import grpc

from Constants import MAX_ATTEMPTS_BY_SERVICE, SERVICE_MAX_ATTEMPTS
from middleware.request_context import current_request_id


class Retry_Interceptor(grpc.UnaryUnaryClientInterceptor):
    def __init__(self, down_stream_service_name = None):
        self.down_stream_service_name = down_stream_service_name

    def intercept_unary_unary(self, continuation, call_details, request):
        request_id = current_request_id.get()
        max_attempts = MAX_ATTEMPTS_BY_SERVICE.get(self.down_stream_service_name, 1)
        final_outcome = None
        for attempt in range(1, max_attempts + 1):
            print(f"Attempt {attempt} for request {request_id}")
            outcome = continuation(call_details, request)
            final_outcome = outcome
            if outcome.code() == grpc.StatusCode.OK:
                return final_outcome
            else:
                trailers = dict(outcome.trailing_metadata() or ())
                claim = trailers.get("x-error-claim")
                # downstream doesnt claim, so dont retry to prevent retry storm
                if claim == "false":
                    return final_outcome
                # if true or not set proceed with retries if available
                if attempt == max_attempts:
                    print(f"Attempt {attempt} failed with status: {outcome.code()}. Exhausted all {max_attempts} attempts to Service {self.down_stream_service_name}.")
                else:
                    print(f"Attempt {attempt} failed with status: {outcome.code()}. Retrying...")
        # we only reach here is error claim from downstream was true or not set, either way we set it to false to prevent retry storm in upstream
        return final_outcome



