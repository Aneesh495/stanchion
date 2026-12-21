"""Exercise timeout handling through the Berry suite runner."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
import shutil
import subprocess
import sys

class SuiteRunnerTest(TestCase):
    def test_suite_directory_is_not_a_test_file(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("scripts", "tests"):
                (root / name).mkdir()
            runner = root / "scripts" / "run_tests.py"
            shutil.copyfile(Path(__file__).with_name("run_tests.py"), runner)
            (root / "tests" / "test_directory.be").mkdir()
            result = subprocess.run([sys.executable, str(runner)],
                                    cwd=tmp, text=True, capture_output=True, timeout=8)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("No test files found", result.stderr)
            self.assertNotIn("Could not start Berry", result.stderr)

    def test_missing_berry_binary_has_an_actionable_diagnostic(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("scripts", "tests"):
                (root / name).mkdir()
            runner = root / "scripts" / "run_tests.py"
            shutil.copyfile(Path(__file__).with_name("run_tests.py"), runner)
            (root / "tests" / "test_one.be").touch()
            result = subprocess.run([sys.executable, str(runner)],
                                    cwd=tmp, text=True, capture_output=True, timeout=8)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("Could not start Berry", result.stderr)
            self.assertIn("make all", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_timed_out_suite_fails_but_remaining_suites_run(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("bin", "scripts", "tests"):
                (root / name).mkdir()
            runner = root / "scripts" / "run_tests.py"
            shutil.copyfile(Path(__file__).with_name("run_tests.py"), runner)
            for name in ("test_a.be", "test_b.be"):
                (root / "tests" / name).touch()
            berry = root / "bin" / "berry"
            berry.write_text(
                "#!/bin/sh\ncase \"$3\" in */test_a.be) exec sleep 2;; esac\n"
                "touch second-suite-ran\n", encoding="utf-8")
            berry.chmod(0o700)
            result = subprocess.run([sys.executable, str(runner), "--timeout", "0.1"],
                                    cwd=tmp, text=True, capture_output=True, timeout=8)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("test_a.be timed out", result.stderr)
            self.assertIn("1 passed, 1 failed", result.stdout)
            self.assertTrue((root / "second-suite-ran").exists())

    def test_non_utf8_failure_output_does_not_abort_the_remaining_suites(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("bin", "scripts", "tests"):
                (root / name).mkdir()
            runner = root / "scripts" / "run_tests.py"
            shutil.copyfile(Path(__file__).with_name("run_tests.py"), runner)
            for name in ("test_a.be", "test_b.be"):
                (root / "tests" / name).touch()
            berry = root / "bin" / "berry"
            berry.write_text(
                "#!/bin/sh\n"
                "case \"$3\" in */test_a.be) printf 'diagnostic: \\377\\n' >&2; exit 7;; esac\n"
                "touch second-suite-ran\n", encoding="utf-8",
            )
            berry.chmod(0o700)
            result = subprocess.run([sys.executable, str(runner)],
                                    cwd=tmp, text=True, capture_output=True, timeout=8)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertTrue((root / "second-suite-ran").exists(), result.stderr)
            self.assertIn("diagnostic:", result.stdout)
            self.assertIn("1 passed, 1 failed", result.stdout)
            self.assertNotIn("Traceback", result.stderr)

    def test_reports_partial_diagnostics_when_a_suite_times_out(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("bin", "scripts", "tests"):
                (root / name).mkdir()
            runner = root / "scripts" / "run_tests.py"
            shutil.copyfile(Path(__file__).with_name("run_tests.py"), runner)
            (root / "tests" / "test_one.be").touch()
            berry = root / "bin" / "berry"
            berry.write_text(
                "#!/bin/sh\nprintf 'checkpoint on stdout\\n'\n"
                "printf 'diagnostic: \\377\\n' >&2\nexec sleep 4\n", encoding="utf-8")
            berry.chmod(0o700)
            result = subprocess.run([sys.executable, str(runner), "--timeout", "0.2"],
                                    cwd=tmp, text=True, capture_output=True, timeout=8)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("test_one.be timed out", result.stderr)
            self.assertIn("checkpoint on stdout", result.stderr)
            self.assertIn("diagnostic:", result.stderr)
            self.assertIn("0 passed, 1 failed", result.stdout)


if __name__ == "__main__":
    main()
