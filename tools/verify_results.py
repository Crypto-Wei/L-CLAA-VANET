#!/usr/bin/env python3
"""Check the submitted data using Python's standard library. Never overwrite it."""
import argparse
import contextlib
import csv
import hashlib
import io
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
from summarize import summarize

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SUMMARIES = ("operations.csv", "batch_summary.csv", "attempts.csv", "bytes.csv")
SUPPLEMENT = ROOT / "L-CLAA-data"
PACKAGE = ROOT / "docs" / "L-CLAA-data.zip"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def integrity():
    """Read only the tracked files listed in the delivery manifest."""
    paths = set()
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        require(match, "Malformed SHA256SUMS line")
        expected, name = match.groups()
        path = (ROOT / name).resolve()
        require(ROOT in path.parents and path not in paths, "Bad manifest path: " + name)
        paths.add(path)
        observed = hashlib.sha256(path.read_bytes()).hexdigest()
        require(observed == expected, "SHA-256 mismatch: " + name)
    for name in ("README.md", "docs/Final_Report.pdf", "src/main.cpp", "Makefile",
                 "tools/verify_results.py", "tests/verify_public.py", "data/full/setup.csv",
                 "data/test-full.log", "data/test-small.log"):
        require((ROOT / name) in paths, "Missing manifest entry: " + name)
    for path in (PACKAGE, SUPPLEMENT / "recheck.py", SUPPLEMENT / "SHA256SUMS",
                 ROOT / "docs/archive/Report_v1.0.0.pdf"):
        require(path in paths, f"Missing manifest entry: {path.relative_to(ROOT)}")
    print(f"[PASS] {len(paths)} listed files match SHA256SUMS", flush=True)
    return paths


def supplemental_results(paths):
    """Compare both ways of obtaining the data, then run the original standalone checks."""
    expected = {p.relative_to(ROOT).as_posix() for p in paths if SUPPLEMENT in p.parents}
    with zipfile.ZipFile(PACKAGE) as z:
        names = z.namelist()
        require(len(names) == len(expected) == 93 and set(names) == expected,
                "The ZIP and L-CLAA-data file lists differ")
        shared = 0
        for name in names:
            path = ROOT / name
            content = path.read_bytes()
            require(z.read(name) == content, "ZIP content mismatch: " + name)
            rel = path.relative_to(SUPPLEMENT)
            base = ROOT / rel
            # The two manifests describe different packages.
            if base in paths and rel.as_posix() != "SHA256SUMS":
                require(base.read_bytes() == content, "Baseline copy differs: " + str(rel))
                shared += 1
        require(shared == 25, "Baseline source or data missing")
    print(f"[PASS] ZIP matches all {len(names)} files; {shared} baseline files identical.",
          flush=True)
    subprocess.run([sys.executable, "-B", "-X", "utf8", "recheck.py"],
                   cwd=SUPPLEMENT, check=True)


def check_summary(expected_path, actual_path):
    """Allow small rounding differences in statistics across Python versions."""
    expected, actual = read_csv(expected_path), read_csv(actual_path)
    require(expected and len(expected) == len(actual), f"{expected_path.name}: row count")
    for row, (left, right) in enumerate(zip(expected, actual), start=2):
        require(list(left) == list(right), f"{expected_path.name}: columns")
        for key, value in left.items():
            observed = right[key]
            if observed == value:
                continue
            location = f"{expected_path.name}: row {row}, {key}"
            # Text and integer fields, including byte counts, must be identical.
            require(re.fullmatch(r"-?\d+\.\d+", value or ""), location)
            require(math.isclose(float(value), float(observed), abs_tol=2e-8,
                                 rel_tol=1e-12), location)


def parameters():
    records = read_csv(DATA / "full/setup.csv")
    expected = dict(n=512, m=25600, q=2**25, k=512, sk=2048, sy=2**48,
                    norm_scale=1.25, window_s=5)
    require(len(records) == 1, "Expected one setup record")
    for field, target in expected.items():
        require(float(records[0][field]) == target, "Unexpected setup value: " + field)
    elapsed = float(records[0]["setup_ms"])
    require(math.isfinite(elapsed) and elapsed > 0, "Invalid setup time")
    print("[PASS] Full-profile parameters match the report.")


def logs():
    for profile, singles, aggregate in (("small", 24, 8), ("full", 1536, 512)):
        lines = (DATA / f"test-{profile}.log").read_text(encoding="utf-8")
        ids = re.findall(r"^\[PASS\] (\d{2}) ", lines, re.MULTILINE)
        require(ids == [f"{n:02d}" for n in range(1, 26)], profile + " test IDs")
        require("25/25 passed" in lines and "NO FAILURES" in lines and
                "[FAIL]" not in lines, profile + " result")
        require("NTL 11.6.0 / GMP 6.3.0" in lines and
                "X and U: 64 entries per matrix" in lines, profile + " reference")
        require(f"Eq. 6: {singles} coordinates | Eq. 7: {aggregate} coordinates" in lines,
                profile + " integer cross-checks")
    bench = (DATA / "bench-full.log").read_text(encoding="utf-8")
    require("100 keys | 1000 signatures | 180 paired runs | ALL PASS" in bench,
            "Benchmark log")
    print("[PASS] Saved test logs: small 25/25, full 25/25; NTL/GMP counts match.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checksums", action="store_true",
                        help="also check SHA256SUMS against the original delivery")
    parser.add_argument("--all", action="store_true",
                        help="check the manifest, baseline, data ZIP and supplementary results")
    options = parser.parse_args()
    if options.checksums or options.all:
        paths = integrity()
    subprocess.run([sys.executable, "-B", str(ROOT / "tests/verify_public.py")],
                   cwd=ROOT, check=True)
    logs()
    parameters()
    # Use original CSVs and a private, short-lived output folder. No fresh timings.
    with tempfile.TemporaryDirectory(prefix="lclaa-check-") as directory:
        dest = Path(directory)
        with contextlib.redirect_stdout(io.StringIO()):
            summarize(DATA / "full", dest)
        for name in SUMMARIES:
            check_summary(DATA / "summary" / name, dest / name)
        batch = read_csv(dest / "batch_summary.csv")
        lengths = read_csv(dest / "bytes.csv")
    require(len(batch) == len(lengths) == 6 and batch[-1]["count"] == "100" and
            lengths[-1]["count"] == "100", "Expected six batch sizes")
    print("[PASS] 100 keys, 1000 signatures, 180 paired runs; 4 summary files match.")
    row, wire = batch[-1], lengths[-1]
    print(f"100 messages | {float(row['seq_mean']):.3f} ms -> "
          f"{float(row['total_mean']):.3f} ms | {float(row['reduction_pct']):.2f}% less time")
    print(f"100 messages | {int(wire['single_frames']):,} B -> "
          f"{int(wire['bundle']):,} B | {float(wire['saved_pct']):.2f}% fewer bytes")
    if options.all:
        supplemental_results(paths)
        print("[PASS] Baseline and supplementary results verified. No new benchmark was run.")
    else:
        print("[PASS] Report data verified. No new benchmark was run.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, StopIteration, csv.Error,
            subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        sys.exit(f"[FAIL] {error or 'missing record'}")

