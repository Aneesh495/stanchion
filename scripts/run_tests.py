#!/usr/bin/env python3
"""
Stanchion Test Suite Runner
Discovers and executes Berry test scripts under tests/
"""

import argparse
import math
import os
import sys
import subprocess
import time

def run_tests(timeout):
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    berry_bin = os.path.join(repo_dir, "bin", "berry")

    module_paths = "lib:core:hal:ocpp:energy:policy:station:diag:sim:protocols:tests"
    runner_cmd = [berry_bin, "-m", module_paths]

    tests_dir = os.path.join(repo_dir, "tests")
    if not os.path.isdir(tests_dir):
        print("No tests directory found.", file=sys.stderr)
        sys.exit(1)

    test_files = sorted([
        f for f in os.listdir(tests_dir)
        if f.startswith("test_") and f.endswith(".be") and f != "test_all.be"
        and os.path.isfile(os.path.join(tests_dir, f))
    ])

    if not test_files:
        print("No test files found under tests/.", file=sys.stderr)
        sys.exit(1)

    print(f"============================================================")
    print(f"Running Stanchion Test Suites with {os.path.basename(berry_bin)}")
    print(f"Found {len(test_files)} test suite file(s)")
    print(f"============================================================")

    passed = 0
    failed = 0
    start_total = time.time()

    for idx, tf in enumerate(test_files, 1):
        tpath = os.path.join(tests_dir, tf)
        t_start = time.time()
        try:
            res = subprocess.run(runner_cmd + [tpath], capture_output=True, text=True,
                                 cwd=repo_dir, timeout=timeout, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired as error:
            failed += 1
            print(f"{tf} timed out after {timeout:g} s", file=sys.stderr)
            for stream, partial in (("STDOUT", error.stdout), ("STDERR", error.stderr)):
                if partial:
                    if isinstance(partial, bytes):
                        partial = partial.decode("utf-8", errors="replace")
                    print(f"--- PARTIAL {stream} ---\n{partial}", file=sys.stderr)
            continue
        except OSError as error:
            print(f"Could not start Berry at {berry_bin}: {error}. Run 'make all' and retry.",
                  file=sys.stderr)
            sys.exit(1)
        elapsed = (time.time() - t_start) * 1000.0

        if res.returncode == 0:
            passed += 1
            status = "PASS"
            print(f"[{idx:02d}/{len(test_files):02d}] {tf:32s} ... {status:4s} ({elapsed:6.1f} ms)")
        else:
            failed += 1
            status = "FAIL"
            print(f"[{idx:02d}/{len(test_files):02d}] {tf:32s} ... {status:4s} ({elapsed:6.1f} ms)")
            print(f"--- STDOUT ---\n{res.stdout}")
            print(f"--- STDERR ---\n{res.stderr}")

    total_elapsed = time.time() - start_total
    print(f"============================================================")
    print(f"Results: {passed} passed, {failed} failed in {total_elapsed:.2f} s")
    print(f"============================================================")

    if failed > 0:
        sys.exit(1)
    else:
        print("All test suites passed successfully.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=30, help="seconds per suite (default: 30)")
    options = parser.parse_args()
    if not math.isfinite(options.timeout) or options.timeout <= 0:
        parser.error("--timeout must be finite and positive")
    run_tests(options.timeout)
