from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True, order=True)
class Finding:
    rule: str
    workspace: str
    rel_path: str
    symbol: str
    normalized_token: str
    line: int
    severity: str


@dataclass
class CheckResult:
    name: str
    status: str
    points: int
    evidence: str


@dataclass
class CapabilityScore:
    name: str
    checks: List[CheckResult]
    verified: int
    unknown_potential: int


@dataclass
class GateTrace:
    workspace: str
    tool: str
    kind: str
    config: str
    status: str
    chain: List[str]
    shared_entry: str


@dataclass
class WorkspaceAudit:
    path: str
    stacks: List[str]
    files: Dict[str, int]


@dataclass
class AuditReport:
    schema_version: str
    revision: Optional[str]
    workspaces: List[WorkspaceAudit]
    gates: List[GateTrace]
    findings: List[Finding]
    ratchet: dict
    capabilities: List[CapabilityScore]
    verified_score: int
    unknown_potential: int
    maturity: str
