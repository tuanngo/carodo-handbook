#!/usr/bin/env python3
"""Interleaved controlled bench: Foundation Final (c5dabf6) vs Targeted Refinement.

Same dataset, clock, batching and CONTROLLED_BENCH| keys as the canonical Foundation study.
Temporary host-side runner; ControlledFoundationBenchTests lives only in worktrees.
"""

from __future__ import annotations

import json
import math
import os
import re
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CARODO = Path("/Users/tuanngo/code/carodo")
DRIVE_DATA = CARODO / "drive-data"
IOS_ENV = CARODO / "carodo-ios" / ".env"

PHASES = {
    "final": CARODO / "carodo-ios-bench-final",
    "refinement": CARODO / "carodo-ios-bench-refinement",
}

EXPECTED_SHA = {
    "final": "c5dabf6",
    "refinement": None,  # filled at runtime from worktree HEAD
}

LINE_RE = re.compile(r"CONTROLLED_BENCH\|(?P<body>.+)$")
KV_RE = re.compile(r"([^=|]+)=([^|]*)")

WARMUPS = int(os.environ.get("CONTROLLED_BENCH_WARMUPS", "5"))
RUNS = int(os.environ.get("CONTROLLED_BENCH_RUNS", "40"))
TRIP_PIN = os.environ.get("CONTROLLED_BENCH_TRIP_PREFIX", "10A8F867")
SIM_ID = os.environ.get("SIM_ID", "")
HOST_TAG = os.environ.get("CONTROLLED_BENCH_HOST", "simulator")


def load_sim_id() -> str:
    if SIM_ID:
        return SIM_ID
    if IOS_ENV.exists():
        for line in IOS_ENV.read_text().splitlines():
            if line.startswith("SIM_ID="):
                return line.split("=", 1)[1].strip()
    raise SystemExit("SIM_ID missing (.env or env)")


def git_sha(tree: Path) -> str:
    r = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=tree, text=True, capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"git rev-parse failed in {tree}: {r.stderr}")
    return r.stdout.strip()


def run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None, timeout: int = 3600) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    print(f"+ ({cwd.name}) {' '.join(cmd)}", flush=True)
    try:
        return subprocess.run(cmd, cwd=cwd, env=merged, text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        subprocess.run(
            ["xcrun", "simctl", "terminate", load_sim_id(), "app.carodo.ios"],
            capture_output=True,
            text=True,
        )
        out = (exc.stdout or "") if isinstance(exc.stdout, str) else (exc.stdout or b"").decode(errors="ignore")
        err = (exc.stderr or "") if isinstance(exc.stderr, str) else (exc.stderr or b"").decode(errors="ignore")
        return subprocess.CompletedProcess(cmd, 124, out, err + f"\nTIMEOUT after {timeout}s\n")


def generate_and_build(phase: str, tree: Path, sim_id: str, derived: Path) -> None:
    derived.mkdir(parents=True, exist_ok=True)
    r = run(["xcodegen", "generate"], cwd=tree)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        raise SystemExit(f"xcodegen failed for {phase}")
    dest = f"platform=iOS Simulator,id={sim_id}"
    r = run(
        [
            "xcodebuild",
            "build-for-testing",
            "-project",
            "Carodo.xcodeproj",
            "-scheme",
            "Carodo",
            "-destination",
            dest,
            "-derivedDataPath",
            str(derived),
            "-quiet",
        ],
        cwd=tree,
        timeout=1800,
    )
    if r.returncode != 0:
        sys.stderr.write(r.stdout[-8000:] + "\n" + r.stderr[-8000:])
        raise SystemExit(f"build-for-testing failed for {phase}")
    print(f"built {phase}", flush=True)


def parse_rows(out: str, phase: str) -> list[dict]:
    rows = []
    for line in out.splitlines():
        m = LINE_RE.search(line)
        if not m:
            continue
        kv = dict(KV_RE.findall(m.group("body")))
        row = {"phase": phase}
        for k, v in kv.items():
            if k.endswith("_ms") or k.endswith("_b") or k in {"fixes", "round"}:
                try:
                    row[k] = float(v) if ("." in v or k.endswith("_ms")) else int(v)
                except ValueError:
                    row[k] = v
            else:
                row[k] = v
        rows.append(row)
    return rows


def test_phase(phase: str, tree: Path, sim_id: str, derived: Path, warmups: int, runs: int, round_base: int) -> list[dict]:
    dest = f"platform=iOS Simulator,id={sim_id}"
    env = {
        "TEST_RUNNER_CARODO_DRIVE_DATA": str(DRIVE_DATA),
        "TEST_RUNNER_CONTROLLED_BENCH_WARMUPS": str(warmups),
        "TEST_RUNNER_CONTROLLED_BENCH_RUNS": str(runs),
        "TEST_RUNNER_CONTROLLED_BENCH_ROUND_BASE": str(round_base),
        "TEST_RUNNER_CONTROLLED_BENCH_TRIP_PREFIX": TRIP_PIN,
        "TEST_RUNNER_CONTROLLED_BENCH_HOST": HOST_TAG,
    }
    r = run(
        [
            "xcodebuild",
            "test-without-building",
            "-project",
            "Carodo.xcodeproj",
            "-scheme",
            "Carodo",
            "-destination",
            dest,
            "-derivedDataPath",
            str(derived),
            "-only-testing:CarodoTests/ControlledFoundationBenchTests/testControlledFoundationBench",
        ],
        cwd=tree,
        env=env,
        timeout=180,
    )
    out = (r.stdout or "") + "\n" + (r.stderr or "")
    (ROOT / f"raw-refcmp-{phase}-r{round_base}.log").write_text(out)
    rows = parse_rows(out, phase)
    print(f"{phase} round_base={round_base}: {len(rows)} measured lines (xcode={r.returncode})", flush=True)
    if len(rows) < runs:
        sys.stderr.write(f"warn: {phase} expected {runs} got {len(rows)}; code={r.returncode}. Retrying once.\n")
        time.sleep(3)
        # Soft reboot sim runner between heavy batches (jetsam hygiene from Foundation study).
        subprocess.run(["xcrun", "simctl", "shutdown", sim_id], capture_output=True, text=True)
        time.sleep(2)
        subprocess.run(["xcrun", "simctl", "boot", sim_id], capture_output=True, text=True)
        time.sleep(4)
        r2 = run(
            [
                "xcodebuild",
                "test-without-building",
                "-project",
                "Carodo.xcodeproj",
                "-scheme",
                "Carodo",
                "-destination",
                dest,
                "-derivedDataPath",
                str(derived),
                "-only-testing:CarodoTests/ControlledFoundationBenchTests/testControlledFoundationBench",
            ],
            cwd=tree,
            env=env,
            timeout=180,
        )
        out2 = (r2.stdout or "") + "\n" + (r2.stderr or "")
        (ROOT / f"raw-refcmp-{phase}-r{round_base}-retry.log").write_text(out2)
        rows = parse_rows(out2, phase)
        print(f"{phase} retry: {len(rows)} lines (xcode={r2.returncode})", flush=True)
        if len(rows) < runs:
            raise SystemExit(f"test failed for {phase} round_base={round_base}: got {len(rows)}/{runs}")
    time.sleep(2)
    return rows


def percentile(xs: list[float], p: float) -> float:
    if not xs:
        return float("nan")
    s = sorted(xs)
    if len(s) == 1:
        return s[0]
    idx = min(len(s) - 1, max(0, int(round((len(s) - 1) * p))))
    return s[idx]


def summarize(rows: list[dict]) -> dict:
    by_phase: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if int(row.get("round", 0)) > 0:
            by_phase[row["phase"]].append(row)

    metrics = [
        "unpack_ms",
        "fingerprint_ms",
        "route_ms",
        "detail_ms",
        "dynamics_ms",
        "analyse_ms",
        "cold_ms",
        "warm_ms",
        "settle_ms",
        "post_settle_ms",
        "e2e_ms",
        "stepped_sum_ms",
    ]
    summary: dict[str, dict] = {}
    for phase, phase_rows in by_phase.items():
        entry: dict = {
            "n": len(phase_rows),
            "trip": phase_rows[0].get("trip"),
            "fixes": phase_rows[0].get("fixes"),
        }
        for m in metrics:
            vals = [float(r[m]) for r in phase_rows if m in r and float(r[m]) >= 0]
            if not vals:
                entry[m] = None
                continue
            entry[m] = {
                "p50": percentile(vals, 0.5),
                "p95": percentile(vals, 0.95),
                "mean": statistics.fmean(vals),
                "stdev": statistics.stdev(vals) if len(vals) > 1 else 0.0,
                "min": min(vals),
                "max": max(vals),
                "n": len(vals),
            }
        # heldTrack estimate (constant per phase; take first measured row)
        for r in phase_rows:
            if "held_track_lru_full_est_b" in r:
                entry["held_track_stride_b"] = r.get("held_track_stride_b")
                entry["held_track_lru_full_est_b"] = r.get("held_track_lru_full_est_b")
                break
        summary[phase] = entry
    return summary


def write_markdown(summary: dict, shas: dict[str, str], started: str, elapsed_s: float) -> Path:
    path = ROOT / "refinement-vs-final-verification.md"

    def p50(phase: str, key: str) -> float | None:
        block = summary.get(phase, {}).get(key)
        return None if not block else block["p50"]

    def p95(phase: str, key: str) -> float | None:
        block = summary.get(phase, {}).get(key)
        return None if not block else block["p95"]

    def fmt(v: float | None) -> str:
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return "—"
        return f"{v:.1f}"

    def pct(a: float | None, b: float | None) -> str:
        if a is None or b is None or b == 0:
            return "—"
        return f"{(a / b - 1.0) * 100:+.1f}%"

    metrics = [
        ("unpack_ms", "Unpack"),
        ("fingerprint_ms", "Fingerprint"),
        ("route_ms", "analysisRoute"),
        ("detail_ms", "detailAnalysis"),
        ("dynamics_ms", "dynamics"),
        ("stepped_sum_ms", "Stepped sum"),
        ("analyse_ms", "analyse"),
        ("cold_ms", "Cold session"),
        ("warm_ms", "Warm"),
        ("settle_ms", "Settle‖Detail"),
        ("post_settle_ms", "Post-settle"),
        ("e2e_ms", "E2E (unpack+analyse)"),
    ]

    lines = [
        "# Targeted Refinement vs Foundation Final — controlled verification",
        "",
        f"**When:** {started} (UTC)",
        f"**Host:** {HOST_TAG}",
        f"**Dataset:** `{DRIVE_DATA}` pin trip `{TRIP_PIN}`",
        f"**Warm-ups / measured runs per phase:** {WARMUPS} / {RUNS}",
        f"**Interleave:** round-robin batches of 5: final → refinement",
        f"**Wall clock:** {elapsed_s:.0f}s",
        f"**SHAs:** final=`{shas['final']}` · refinement=`{shas['refinement']}`",
        f"**Build:** Debug simulator (shared `SIM_ID`), separate DerivedData per worktree",
        f"**Boundaries:** same `CONTROLLED_BENCH|` keys as [`controlled-verification.md`](controlled-verification.md)",
        "",
        "## p50 comparison (Refinement vs Final)",
        "",
        "| Metric | Final p50 | Refinement p50 | Δ | Final p95 | Refinement p95 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for key, label in metrics:
        lines.append(
            f"| {label} | {fmt(p50('final', key))} | {fmt(p50('refinement', key))} | "
            f"{pct(p50('refinement', key), p50('final', key))} | "
            f"{fmt(p95('final', key))} | {fmt(p95('refinement', key))} |"
        )

    lines.extend(["", "## Per-phase detail (p50 / p95 / mean ± stdev)", ""])
    for phase in ("final", "refinement"):
        block = summary.get(phase)
        if not block:
            continue
        lines.append(f"### {phase} (n={block['n']}, trip={block.get('trip')}, fixes={block.get('fixes')})")
        lines.append("")
        lines.append("| Metric | p50 | p95 | mean | stdev |")
        lines.append("|---|---:|---:|---:|---:|")
        for key, label in metrics:
            m = block.get(key)
            if not m:
                lines.append(f"| {label} | — | — | — | — |")
            else:
                lines.append(
                    f"| {label} | {m['p50']:.1f} | {m['p95']:.1f} | {m['mean']:.1f} | {m['stdev']:.1f} |"
                )
        lines.append("")

    ref = summary.get("refinement", {})
    est = ref.get("held_track_lru_full_est_b")
    stride = ref.get("held_track_stride_b")
    if isinstance(est, (int, float)):
        est_bullet = (
            f"- LRU-full estimate = capacity × fixes × stride = **{est / (1024 * 1024):.2f} MiB** "
            f"({int(est):,} bytes)"
        )
    else:
        est_bullet = "- LRU-full estimate = —"
    lines.extend(
        [
            "## heldTrack retained-memory trade-off (structural)",
            "",
            "- `JourneyDetailCache.capacity` = 6",
            f"- `MemoryLayout<TripSample>.stride` = {stride if stride is not None else '—'} bytes",
            est_bullet,
            "- Unpacked-array stride upper bound (not Instruments RSS). Gaps / Entry overhead / "
            "allocator slack are extra. Final had no `heldTrack` (0 for this path).",
            "- Trade-off: same-session reopen can skip unpack for passages/provinces; cost is "
            "retaining up to 6 unpacked tracks until LRU eviction.",
            "",
            "## Complexity contracts checked in this study",
            "",
            "- **Douglas–Peucker (`RouteSimplifier`):** classic worst-case **O(n²)**; explicit stack "
            "avoids deep recursion only — not a work bound. Accepted at finish/recovery off main actor.",
            "- **Percentiles:** nearest-rank semantics vs sorted copy; DEBUG force exercises sort fallback.",
            "",
            "## PV-50",
            "",
            "Unchanged: Release/device gate before TestFlight — not this Simulator Debug study.",
            "",
        ]
    )
    path.write_text("\n".join(lines) + "\n")
    return path


def main() -> None:
    sim_id = load_sim_id()
    if not DRIVE_DATA.is_dir():
        raise SystemExit(f"missing drive-data: {DRIVE_DATA}")

    shas = {}
    for phase, tree in PHASES.items():
        if not tree.is_dir():
            raise SystemExit(f"missing worktree {tree}")
        shas[phase] = git_sha(tree)
        if phase == "final" and not shas[phase].startswith("c5dabf6"):
            raise SystemExit(f"final worktree expected c5dabf6, got {shas[phase]}")

    started = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")
    t0 = time.time()
    derived_root = Path("/tmp/carodo-refinement-vs-final-dd")
    skip_build = os.environ.get("CONTROLLED_BENCH_SKIP_BUILD") == "1"
    for phase, tree in PHASES.items():
        if skip_build:
            print(f"skip build {phase}", flush=True)
        else:
            generate_and_build(phase, tree, sim_id, derived_root / phase)

    batch = 5
    all_rows: list[dict] = []
    rounds = max(1, math.ceil(RUNS / batch))
    for r in range(rounds):
        remaining = RUNS - r * batch
        n = min(batch, remaining)
        for phase, tree in PHASES.items():
            warm = WARMUPS if r == 0 else 2
            try:
                rows = test_phase(
                    phase, tree, sim_id, derived_root / phase, warmups=warm, runs=n, round_base=r * batch
                )
            except SystemExit as exc:
                print(f"retry once after failure: {exc}", flush=True)
                time.sleep(3.0)
                rows = test_phase(
                    phase,
                    tree,
                    sim_id,
                    derived_root / phase,
                    warmups=max(warm, 2),
                    runs=n,
                    round_base=r * batch,
                )
            all_rows.extend(rows)
            time.sleep(1.0)

    summary = summarize(all_rows)
    (ROOT / "refinement-vs-final-verification.json").write_text(
        json.dumps({"started": started, "shas": shas, "summary": summary, "rows": all_rows}, indent=2)
    )
    md = write_markdown(summary, shas, started, time.time() - t0)
    print(f"wrote {md}", flush=True)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
