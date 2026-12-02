from dataclasses import dataclass, field


@dataclass(frozen=True)
class EgressLog:
    service: str
    procedure: str
    failed: bool



@dataclass
class IngressLog:
    service: str
    procedure: str
    outbound_calls: list[EgressLog] = field(default_factory=list)