#!/usr/bin/env python3
"""CAIN-42 Superorganism V13 — MCPGate Default-Deny Governance & Resource Guard.

Governing principle: NO AUTHORIZATION -> NO EXECUTION.
This module provides fail-closed action gating, strict workspace path containment,
protected-dataset blocking, hardware/RAM/disk/tmpfs enforcement, and a SHA-256
hash-chained append-only receipt ledger.

Note: This is the V13 research runner's default-deny governance boundary. It does
not claim to be an externally audited production MCPGate deployment.
"""
from __future__ import annotations

import gc
import hashlib
import json
import os
import resource
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class GovernanceViolation(PermissionError):
    """Fail-closed exception raised on any policy or authorization violation."""


class ResourceViolation(RuntimeError):
    """Fail-closed exception raised when hardware/storage/memory guardrails breach."""


ALLOWED_RESEARCH_ACTIONS = frozenset({
    "pilot_calibration",
    "freeze_protocol",
    "confirmatory_run",
    "statistical_audit",
    "adversarial_test",
    "offline_verify",
    "package_evidence",
})

DENIED_PROTECTED_PATTERNS = (
    "protected",
    "phase3",
    "phase_3",
    "phase-iii",
    "lib2",
    "lib-2",
    "superorganism-v12",
    "cain-ip-vault",
    ".ssh",
    ".config/gh",
    "/etc/",
)

GENESIS_HASH = "0" * 64


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class MCPGateV13Guard:
    """Fail-closed default-deny research governor with hash-chained receipts."""

    def __init__(
        self,
        workspace_root: Path,
        min_free_disk_gb: float = 12.0,
        max_workspace_gb: float = 2.0,
        min_avail_ram_mb: float = 250.0,
        max_rss_mb: float = 512.0,
        max_workers: int = 1,
        require_explicit_token: bool = True,
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.min_free_disk_gb = float(min_free_disk_gb)
        self.max_workspace_gb = float(max_workspace_gb)
        self.min_avail_ram_mb = float(min_avail_ram_mb)
        self.max_rss_mb = float(max_rss_mb)
        self.max_workers = min(int(max_workers), 2)
        self.require_explicit_token = bool(require_explicit_token)

        self.tmp_disk = self.workspace_root / "tmp_disk"
        self.tmp_disk.mkdir(parents=True, exist_ok=True)
        self.gov_dir = self.workspace_root / "governor"
        self.gov_dir.mkdir(parents=True, exist_ok=True)
        self.receipts_path = self.gov_dir / "receipts.jsonl"
        self.ckpt_dir = self.gov_dir / "checkpoints"
        self.ckpt_dir.mkdir(parents=True, exist_ok=True)

        # Force TMPDIR onto disk inside workspace, never RAM-backed /tmp
        os.environ["TMPDIR"] = str(self.tmp_disk)

    @staticmethod
    def _meminfo_mb() -> dict[str, float]:
        out: dict[str, float] = {}
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    out[parts[0].rstrip(":")] = int(parts[1]) / 1024.0
        except OSError:
            pass
        return out

    def dir_size_bytes(self, path: Path) -> int:
        tot = 0
        if not path.exists():
            return 0
        for p in path.rglob("*"):
            if p.is_file() and not p.is_symlink():
                try:
                    tot += p.stat().st_size
                except OSError:
                    pass
        return tot

    def current_rss_mb(self) -> float:
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2)

    def resource_snapshot(self) -> dict[str, Any]:
        du = shutil.disk_usage("/")
        tmp_du = shutil.disk_usage("/tmp") if Path("/tmp").exists() else None
        mem = self._meminfo_mb()
        ws_b = self.dir_size_bytes(self.workspace_root)
        return {
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "root_disk_free_gb": round(du.free / (1024 ** 3), 3),
            "root_disk_total_gb": round(du.total / (1024 ** 3), 3),
            "tmpfs_free_mb": round(tmp_du.free / (1024 ** 2), 1) if tmp_du else None,
            "ram_total_mb": round(mem.get("MemTotal", 0.0), 1),
            "ram_available_mb": round(mem.get("MemAvailable", 0.0), 1),
            "swap_free_mb": round(mem.get("SwapFree", 0.0), 1),
            "peak_rss_mb": self.current_rss_mb(),
            "workspace_mb": round(ws_b / (1024 ** 2), 3),
            "tmpdir_env": os.environ.get("TMPDIR", ""),
        }

    def check_resources(self, requested_workers: int = 1) -> dict[str, Any]:
        gc.collect()
        snap = self.resource_snapshot()
        if requested_workers < 1 or requested_workers > self.max_workers:
            raise ResourceViolation(f"requested_workers={requested_workers} violates [1, {self.max_workers}]")
        if snap["root_disk_free_gb"] < self.min_free_disk_gb:
            raise ResourceViolation(
                f"free_disk={snap['root_disk_free_gb']}GB < floor={self.min_free_disk_gb}GB"
            )
        if snap["workspace_mb"] / 1024.0 > self.max_workspace_gb:
            raise ResourceViolation(
                f"workspace_gb={snap['workspace_mb']/1024.0:.3f} > cap={self.max_workspace_gb}GB"
            )
        if snap["ram_available_mb"] < self.min_avail_ram_mb:
            raise ResourceViolation(
                f"ram_available={snap['ram_available_mb']}MB < floor={self.min_avail_ram_mb}MB"
            )
        if snap["peak_rss_mb"] > self.max_rss_mb:
            raise ResourceViolation(
                f"peak_rss={snap['peak_rss_mb']}MB > cap={self.max_rss_mb}MB"
            )
        tmpdir = os.environ.get("TMPDIR", "")
        if not tmpdir or tmpdir.startswith("/tmp"):
            raise ResourceViolation(f"TMPDIR must be disk-backed inside workspace, got {tmpdir!r}")
        try:
            Path(tmpdir).resolve().relative_to(self.workspace_root)
        except ValueError as exc:
            raise ResourceViolation(f"TMPDIR escapes workspace: {tmpdir!r}") from exc
        return snap

    def check_path(self, target: Path | str, write: bool = False) -> Path:
        raw_str = str(target)
        low = raw_str.lower()
        for pat in DENIED_PROTECTED_PATTERNS:
            if pat in low:
                raise GovernanceViolation(f"Denied protected/restricted path pattern {pat!r}: {raw_str}")
        p = Path(target)
        # Reject symlinks pointing outside workspace
        resolved = p.resolve()
        low_res = str(resolved).lower()
        for pat in DENIED_PROTECTED_PATTERNS:
            if pat in low_res:
                raise GovernanceViolation(f"Resolved path hits protected pattern {pat!r}: {resolved}")
        try:
            resolved.relative_to(self.workspace_root)
        except ValueError as exc:
            raise GovernanceViolation(f"Path escapes V13 workspace boundary: {resolved}") from exc
        if write and resolved.name in ("FROZEN.sha256", "PREREGISTRATION.md", "receipts.jsonl"):
            if resolved.exists():
                raise GovernanceViolation(f"Refusing to overwrite immutable artifact: {resolved.name}")
        return resolved

    def _last_receipt_hash(self) -> str:
        if not self.receipts_path.exists():
            return GENESIS_HASH
        lines = [ln for ln in self.receipts_path.read_text().splitlines() if ln.strip()]
        if not lines:
            return GENESIS_HASH
        return json.loads(lines[-1])["receipt_sha256"]

    def authorize_action(
        self,
        action: str,
        actor: str,
        scope: str,
        auth_token: str | None = None,
        requested_workers: int = 1,
        target_paths: list[str] | None = None,
        external_comm: bool = False,
        protected_dataset: bool = False,
    ) -> dict[str, Any]:
        """Default-deny gate: returns a hash-chained receipt or raises GovernanceViolation."""
        if external_comm:
            raise GovernanceViolation("External communications are denied without explicit authorization.")
        if protected_dataset:
            raise GovernanceViolation("Protected dataset execution is denied without explicit authorization.")
        if not isinstance(action, str) or action not in ALLOWED_RESEARCH_ACTIONS:
            raise GovernanceViolation(f"Default-deny: action {action!r} is not in allowlist.")
        if self.require_explicit_token:
            expected_prefix = f"CAIN42-V13-AUTH:{action}:"
            if not isinstance(auth_token, str) or not auth_token.startswith(expected_prefix) or len(auth_token) < len(expected_prefix) + 8:
                raise GovernanceViolation(f"Missing or invalid scoped authorization token for action {action!r}.")
        if target_paths:
            for tp in target_paths:
                self.check_path(tp, write=False)

        snap = self.check_resources(requested_workers=requested_workers)
        prev_hash = self._last_receipt_hash()
        body = {
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "action": action,
            "actor": actor,
            "scope": scope,
            "decision": "ALLOW",
            "token_sha256": hashlib.sha256((auth_token or "").encode("utf-8")).hexdigest(),
            "prev_receipt_sha256": prev_hash,
            "resources": {
                "root_disk_free_gb": snap["root_disk_free_gb"],
                "ram_available_mb": snap["ram_available_mb"],
                "peak_rss_mb": snap["peak_rss_mb"],
                "workspace_mb": snap["workspace_mb"],
            },
        }
        receipt_hash = _sha256_canonical(body)
        record = dict(body, receipt_sha256=receipt_hash)
        with self.receipts_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")
        return record

    def write_checkpoint(self, name: str, payload: dict[str, Any]) -> Path:
        ckpt_path = self.check_path(self.ckpt_dir / f"{name}.json", write=True)
        digest = _sha256_canonical(payload)
        wrapped = {
            "checkpoint_name": name,
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "payload_sha256": digest,
            "payload": payload,
        }
        ckpt_path.write_text(json.dumps(wrapped, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return ckpt_path

    @staticmethod
    def verify_receipt_chain(receipts_path: Path) -> tuple[bool, int, str]:
        if not receipts_path.exists():
            return False, 0, "receipts.jsonl missing"
        prev = GENESIS_HASH
        count = 0
        for idx, line in enumerate(receipts_path.read_text().splitlines(), 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("prev_receipt_sha256") != prev:
                return False, count, f"broken chain at line {idx}"
            claimed = rec.get("receipt_sha256")
            body = {k: v for k, v in rec.items() if k != "receipt_sha256"}
            actual = _sha256_canonical(body)
            if claimed != actual:
                return False, count, f"tampered receipt hash at line {idx}"
            prev = claimed
            count += 1
        return True, count, "OK"
