import ctypes
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from ctypes import wintypes
from pathlib import Path
from unittest.mock import Mock, patch


RUNNER = Path(__file__).resolve().parents[1] / "scripts" / "bounded_exec.py"
runner_spec = importlib.util.spec_from_file_location("bounded_exec", RUNNER)
bounded_exec = importlib.util.module_from_spec(runner_spec)
runner_spec.loader.exec_module(bounded_exec)


class BoundedExecCliTests(unittest.TestCase):
    def assert_usage_error(self, arguments, message):
        with patch.object(sys, "argv", [str(RUNNER), *arguments]), \
                patch.object(bounded_exec, "run") as run, redirect_stderr(io.StringIO()) as stderr:
            with self.assertRaises(SystemExit) as error:
                bounded_exec.main()

        run.assert_not_called()
        self.assertEqual(error.exception.code, 2)
        self.assertIn(message, stderr.getvalue().splitlines()[-1])
        self.assertNotIn("PILLOW_EXEC ", stderr.getvalue())

    def test_timeout_is_required_and_must_be_numeric(self):
        for arguments in (["--", "command"], ["--timeout=invalid", "--", "command"]):
            with self.subTest(arguments=arguments):
                self.assert_usage_error(arguments, "--timeout")

    def test_timeout_must_be_finite_and_positive(self):
        for timeout in ("0", "-1", "nan", "inf", "-inf"):
            with self.subTest(timeout=timeout):
                self.assert_usage_error(
                    [f"--timeout={timeout}", "--", "command"],
                    "--timeout must be finite and positive",
                )

    def test_command_is_required_after_separator(self):
        for command in ([], ["--"], ["command"]):
            with self.subTest(command=command):
                self.assert_usage_error(["--timeout", "4", *command], "supply a command after --")

    def test_non_windows_emits_runner_error_without_running_command(self):
        arguments = [str(RUNNER), "--timeout", "4", "--", "command"]
        for platform in ("linux", "darwin"):
            with self.subTest(platform=platform), patch.object(sys, "platform", platform), \
                    patch.object(sys, "argv", arguments), patch.object(bounded_exec, "run") as run, \
                    redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(bounded_exec.main(), 125)
                run.assert_not_called()

                output = stderr.getvalue()
                self.assertIn("requires Windows", output)
                prefix = "PILLOW_EXEC "
                records = [line[len(prefix):] for line in output.splitlines() if line.startswith(prefix)]
                self.assertEqual(len(records), 1, output)
                receipt = json.loads(records[0])
                self.assertGreaterEqual(receipt.pop("elapsed_ms"), 0)
                self.assertEqual(receipt, {
                    "status": "runner_error", "exit_code": 125,
                    "tree": "unverified", "tree_scope": "job",
                })


class BoundedExecDeadlineTests(unittest.TestCase):
    def run_with_delayed_observation(self, finished_at_ms):
        now_ms = 0
        deadline_ms = 100
        resumed_at_ms = 120
        deadline_key = None
        waits = 0
        packets = [(0, 1, 6), (finished_at_ms, 1, 4)]

        def sleep(seconds):
            nonlocal now_ms
            now_ms += round(seconds * 1000)
            if now_ms >= deadline_ms:
                now_ms = max(now_ms, resumed_at_ms)

        def query_job(_job, _kind, buffer, _size, _returned):
            info = ctypes.cast(buffer, ctypes.POINTER(bounded_exec.BasicAccounting))
            info.contents.active_processes = int(now_ms < finished_at_ms)
            return True

        def associate_deadline(_packet, _port, _timer, key, *_args):
            nonlocal deadline_key
            deadline_key = key
            return 0

        def arm_timer(_timer, due_time, *_args):
            ticks = ctypes.cast(due_time, ctypes.POINTER(ctypes.c_int64)).contents.value
            packets.append((now_ms - ticks / 10_000, deadline_key, 0))
            packets.sort()
            return True

        def wait_for_message(_port, message, completion_key, _overlapped, _wait_ms):
            nonlocal now_ms, waits
            waits += 1
            if waits == 2:
                now_ms = resumed_at_ms
                return False
            if not packets:
                return False
            _, key, code = packets.pop(0)
            ctypes.cast(message, ctypes.POINTER(wintypes.DWORD)).contents.value = code
            ctypes.cast(completion_key, ctypes.POINTER(ctypes.c_size_t)).contents.value = key
            return True

        api = Mock()
        api.CreateIoCompletionPort.return_value = 1
        api.CreateWaitableTimerExW.return_value = 2
        api.NtCreateWaitCompletionPacket.return_value = 0
        api.NtAssociateWaitCompletionPacket.side_effect = associate_deadline
        api.SetWaitableTimer.side_effect = arm_timer
        api.QueryInformationJobObject.side_effect = query_job
        api.GetQueuedCompletionStatus.side_effect = wait_for_message
        process = Mock(pid=1, stdin=io.BytesIO())
        process.wait.return_value = 7
        clock = Mock(monotonic=lambda: now_ms / 1000, sleep=sleep)

        with patch.object(bounded_exec, "windows_api", return_value=api), \
                patch.object(bounded_exec, "launch", return_value=process), \
                patch.object(bounded_exec, "time", clock), \
                patch.object(ctypes, "get_last_error", return_value=258, create=True):
            return bounded_exec.run(["command"], deadline_ms / 1000)

    def test_tree_finishing_before_deadline_completes_after_delayed_observation(self):
        result = self.run_with_delayed_observation(finished_at_ms=75)
        self.assertEqual(result, ("completed", 7, "stopped"))

    def test_tree_finishing_after_deadline_times_out_after_delayed_observation(self):
        result = self.run_with_delayed_observation(finished_at_ms=110)
        self.assertEqual(result, ("timed_out", 124, "stopped"))


class BoundedExecReceiptTests(unittest.TestCase):
    def test_unexpected_exception_emits_runner_error_receipt(self):
        code = (
            "import sys\n"
            "from types import SimpleNamespace\n"
            "from unittest.mock import patch\n"
            "import bounded_exec\n"
            "runner_sys = SimpleNamespace(platform='win32', stderr=sys.stderr)\n"
            "with patch.object(bounded_exec, 'sys', runner_sys), "
            "patch.object(bounded_exec, 'run', side_effect=RuntimeError('internal failure details')):\n"
            "    sys.exit(bounded_exec.main())\n"
        )
        result = subprocess.run(
            [sys.executable, "-B", "-c", code, "--timeout", "4", "--", "command"],
            cwd=RUNNER.parent, capture_output=True, text=True, timeout=10,
        )

        self.assertEqual(result.returncode, 125, result.stderr)
        prefix = "PILLOW_EXEC "
        lines = result.stderr.splitlines()
        records = [line for line in lines if line.startswith(prefix)]
        self.assertEqual(len(records), 1, result.stderr)
        self.assertEqual(lines[-1], records[0])
        receipt = json.loads(records[0][len(prefix):])
        self.assertEqual(receipt["status"], "runner_error")
        self.assertEqual(receipt["exit_code"], 125)
        self.assertEqual(receipt["tree"], "unverified")
        self.assertEqual(receipt["tree_scope"], "job")
        self.assertNotIn("internal failure details", result.stderr)


@unittest.skipUnless(sys.platform == "win32", "requires Windows Job Objects")
class BoundedExecTests(unittest.TestCase):
    def run_command(self, code, timeout=4, *args):
        return self.run_executable([sys.executable, "-c", code, *args], timeout)

    def run_executable(self, command, timeout):
        result = subprocess.run(
            [sys.executable, str(RUNNER), "--timeout", str(timeout), "--", *command],
            capture_output=True, text=True, timeout=10,
        )
        prefix = "PILLOW_EXEC "
        records = [line[len(prefix):] for line in result.stderr.splitlines()
                   if line.startswith(prefix)]
        self.assertEqual(len(records), 1, result.stderr)
        receipt = json.loads(records[0])
        self.assertEqual(receipt["tree_scope"], "job")
        return result, receipt

    def test_command_gets_eof_and_keeps_its_exit_code(self):
        result, receipt = self.run_command(
            "import sys; print(repr(sys.stdin.read()), flush=True); sys.exit(124)"
        )
        self.assertEqual(result.stdout.strip(), "''")
        self.assertEqual(result.returncode, 124)
        self.assertEqual(receipt["status"], "completed")
        self.assertEqual(receipt["exit_code"], 124)
        self.assertEqual(receipt["tree"], "stopped")

    def test_missing_executable_is_a_runner_error(self):
        with tempfile.TemporaryDirectory() as directory:
            command = [str(Path(directory) / "missing.exe")]
            result, receipt = self.run_executable(command, 4)
        self.assertEqual(result.returncode, 125)
        self.assertEqual(receipt["status"], "runner_error")
        self.assertEqual(receipt["tree"], "stopped")

    def test_receipt_starts_on_its_own_line_after_partial_stderr(self):
        result, receipt = self.run_command("import sys; sys.stderr.write('partial output')")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr.splitlines()[0], "partial output")
        self.assertEqual(receipt["status"], "completed")
        self.assertEqual(receipt["tree"], "stopped")

    def test_timeout_stops_child_after_root_exits(self):
        with tempfile.TemporaryDirectory(prefix="pillow test ") as directory:
            started = Path(directory) / "started"
            child_code = (
                "from pathlib import Path; import os,sys,time; "
                "Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(30)"
            )
            parent_code = (
                "import subprocess,sys; "
                f"subprocess.Popen([sys.executable, '-c', {child_code!r}, sys.argv[1]])"
            )
            result, receipt = self.run_command(parent_code, 2, str(started))
            self.assertTrue(started.is_file(), result.stderr)
            self.assertEqual(result.returncode, 124)
            self.assertEqual(receipt["status"], "timed_out")
            self.assertEqual(receipt["tree"], "stopped")
            processes = subprocess.check_output(
                ["tasklist", "/FI", f"PID eq {started.read_text()}", "/FO", "CSV", "/NH"],
                text=True, timeout=5,
            )
            self.assertNotIn(f'"{started.read_text()}"', processes)


if __name__ == "__main__":
    unittest.main()
