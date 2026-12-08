# Retry Amplification in Python gRPC

One client request made **81 calls to a failing service** when every hop retried independently. With error ownership, the same request made **3 calls** to that service. The client received `INTERNAL` in both runs.

```text
Client → A → B → C → D → E
```

The business logic is deliberately simplified to focus on retries. Each service exposes the same unary `SayHello` RPC. A through D forward the request, and E always fails with `INTERNAL`. A can also return a fallback to demonstrate what happens when a dependency is fail-open.

## Measured results

| Configuration | A | B | C | D | E | Client result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Independent retries | 1 | 3 | 9 | 27 | 81 | `INTERNAL` |
| Ownership-aware retries | 1 | 1 | 1 | 1 | 3 | `INTERNAL` |
| Ownership-aware retries with A in fail-open mode | 1 | 1 | 1 | 1 | 3 | Successful fallback |

The counts are incoming RPCs per service for one client attempt. Each service-to-service call allows up to three total attempts. In the ownership-aware runs, only D retries, so E receives one initial attempt and two retries.

## Run the demo

Use Python 3.12, the version used to verify the demo. Create a virtual environment and install the runtimes required by the checked-in gRPC stubs.

```shell
python -m venv .venv
```

Activate it with `.venv/Scripts/Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash on macOS or Linux. Then install the dependencies:

```shell
python -m pip install grpcio==1.85.4 protobuf==7.36.2
```

From the project root, run each command in its own terminal with the same Python environment. Start E first and work toward A.

```shell
python service_e.py
python service_d.py
python service_c.py
python service_b.py
python service_a.py
```

When all five services are listening, send one request from a sixth terminal:

```shell
python client.py
```

With fresh processes, the service logs show the counts in the ownership-aware row above. The services listen locally on ports `50051` through `50055`; the older single-service `server.py` also uses A's port, `50051`.

To try the fallback, stop A and start it with `python service_a.py --fail-open`, then run the client again. It should print `Fallback response from Service A`. The other services keep their running counters, so compare the increase in each counter for that request.

### Reproduce the independent-retry baseline

Stop the running services to free their ports. The earlier implementation is available in a separate Git worktree:

```shell
git worktree add --detach ../retry-baseline 79a1616
```

Repeat the five server commands and the client command from `../retry-baseline`, using the same Python environment. Each caller exhausts its three attempts, so the request count triples at each hop.

## How the retry decision works

Each service uses a local request ID to link one incoming request to the downstream work it triggered. The outbound interceptor records the result **after** retries finish. When the handler fails, the inbound interceptor combines those recorded outcomes with the saved dependency measurements and writes the `x-error-claim` gRPC trailer.

| Claim | Meaning and caller behavior |
| --- | --- |
| `true` | The service claims the error. The caller can use its configured attempts. |
| `false` | The service attributes its failure to a failed fail-close dependency. The caller stops retrying. |
| Absent | The dependency evidence is inconclusive or missing. The caller can use its configured attempts. |

E claims its failure because it has no downstream calls. D retries E, then sends `false` on its own error response. C stops retrying D, and the same decision repeats upstream. In fail-open mode, A returns a successful fallback after B fails.

## Dependency measurements

A dependency is a directed connection between two RPC endpoints. Each saved entry in [`Constants.py`](Constants.py) contains two counts: how often both sides failed, and how often the downstream call failed after retries. Dividing the first by the second estimates how often a downstream failure coincides with a caller failure.

| Connection | A propagates B's error | A returns a fallback |
| --- | ---: | ---: |
| A → B | 10/10 | 0/10 |
| B → C | 10/10 | 10/10 |
| C → D | 10/10 | 10/10 |
| D → E | 10/10 | 10/10 |

A ratio of at least 80% is classified as fail-close. A ratio of at most 20% is classified as fail-open. Ratios in between, and edges without observations, are unknown. D → E contributes one observation per completed D request, even when D makes three attempts.

The demo uses fixed snapshots from two ten-request trials. A selects the snapshot that matches its startup mode. If the service behavior changes, collect fresh measurements before relying on those counts.

For a smaller metric experiment, leave B stopped and run `python run_fail_open_experiment.py`. That script deliberately mixes nine fail-close requests with one fail-open request and reports 9/10 for A → B.

## References

- [How Uber Protects Against Retry Storms](https://www.uber.com/us/en/blog/protecting-against-retry-storms/)
- [Large-Scale Automated Dependency Analysis Across Uber’s Service Mesh](https://www.uber.com/us/en/blog/automated-dependency-analysis/)
