CLIENT_MAX_ATTEMPTS = 1
SERVICE_MAX_ATTEMPTS = 3

SERVICE_A_PORT = 50051
SERVICE_B_PORT = 50052
SERVICE_C_PORT = 50053
SERVICE_D_PORT = 50054
SERVICE_E_PORT = 50055
FAIL_CLOSE_THRESHOLD = 0.8
FAIL_OPEN_THRESHOLD = 0.2

# Trial counts are (both failed, downstream failed) for each endpoint pair.
FAIL_CLOSE_TRIAL_COUNTS = {
    ("Service A", "/Greeter/SayHello", "Service B", "/Greeter/SayHello"): (10, 10),
    ("Service B", "/Greeter/SayHello", "Service C", "/Greeter/SayHello"): (10, 10),
    ("Service C", "/Greeter/SayHello", "Service D", "/Greeter/SayHello"): (10, 10),
    ("Service D", "/Greeter/SayHello", "Service E", "/Greeter/SayHello"): (10, 10),
}
FAIL_OPEN_TRIAL_COUNTS = {
    **FAIL_CLOSE_TRIAL_COUNTS,
    ("Service A", "/Greeter/SayHello", "Service B", "/Greeter/SayHello"): (0, 10),
}

MAX_ATTEMPTS_BY_SERVICE = {
    "B": SERVICE_MAX_ATTEMPTS,
    "C": SERVICE_MAX_ATTEMPTS,
    "D": SERVICE_MAX_ATTEMPTS,
    "E": SERVICE_MAX_ATTEMPTS,
}
