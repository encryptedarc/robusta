"""Run one approved Windows command with closed stdin and a Windows Job Object deadline."""

import argparse
import ctypes
import json
import math
import os
import subprocess
import sys
import time
from ctypes import wintypes


TIMEOUT_EXIT = 124
RUNNER_ERROR_EXIT = 125
POLL_SECONDS = 0.05
CLEANUP_SECONDS = 3
JOB_BASIC_ACCOUNTING = 1
JOB_ASSOCIATE_COMPLETION_PORT = 7
JOB_EXTENDED_LIMITS = 9
JOB_ACTIVE_PROCESS_ZERO = 4
JOB_COMPLETION_KEY = 1
DEADLINE_COMPLETION_KEY = 2
KILL_ON_JOB_CLOSE = 0x2000
PROCESS_TERMINATE = 0x0001
PROCESS_SET_QUOTA = 0x0100
CREATE_WAITABLE_TIMER_HIGH_RESOLUTION = 0x00000002
TIMER_MODIFY_STATE = 0x00000002
SYNCHRONIZE = 0x00100000
GENERIC_ALL = 0x10000000
WAIT_TIMEOUT = 258
ERROR_PROC_NOT_FOUND = 127
TIMER_TICKS_PER_SECOND = 10_000_000

# The launcher cannot create descendants until it is attached to the job.
GATED_LAUNCH = """\
import msvcrt, os, subprocess, sys
status = msvcrt.open_osfhandle(int(sys.argv[1]), os.O_WRONLY)
os.set_inheritable(status, False)
if sys.stdin.buffer.read(1) != b'1':
    sys.exit(125)
try:
    code = subprocess.call(sys.argv[2:], stdin=subprocess.DEVNULL)
except OSError as error:
    os.write(status, b'E')
    print(f'Pillow could not start the command (WinError {error.winerror})', file=sys.stderr)
    sys.exit(125)
sys.exit(code)
"""


class BasicLimits(ctypes.Structure):
    _fields_ = [
        ("process_time", ctypes.c_int64),
        ("job_time", ctypes.c_int64),
        ("flags", wintypes.DWORD),
        ("min_working_set", ctypes.c_size_t),
        ("max_working_set", ctypes.c_size_t),
        ("active_process_limit", wintypes.DWORD),
        ("affinity", ctypes.c_size_t),
        ("priority", wintypes.DWORD),
        ("scheduling_class", wintypes.DWORD),
    ]


class ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("basic", BasicLimits),
        ("io_counters", ctypes.c_uint64 * 6),
        ("process_memory_limit", ctypes.c_size_t),
        ("job_memory_limit", ctypes.c_size_t),
        ("peak_process_memory", ctypes.c_size_t),
        ("peak_job_memory", ctypes.c_size_t),
    ]


class BasicAccounting(ctypes.Structure):
    _fields_ = [
        ("user_time", ctypes.c_int64),
        ("kernel_time", ctypes.c_int64),
        ("period_user_time", ctypes.c_int64),
        ("period_kernel_time", ctypes.c_int64),
        ("page_faults", wintypes.DWORD),
        ("total_processes", wintypes.DWORD),
        ("active_processes", wintypes.DWORD),
        ("terminated_processes", wintypes.DWORD),
    ]


class CompletionPortAssociation(ctypes.Structure):
    _fields_ = [("key", ctypes.c_void_p), ("port", wintypes.HANDLE)]


def windows_api():
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    native = ctypes.WinDLL("ntdll")
    handle, dword, pointer, boolean = (
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.BOOL,
    )
    signatures = {
        "CreateIoCompletionPort": (handle, handle, handle, ctypes.c_size_t, dword),
        "GetQueuedCompletionStatus": (
            boolean, handle, ctypes.POINTER(dword), ctypes.POINTER(ctypes.c_size_t),
            ctypes.POINTER(pointer), dword,
        ),
        "CreateWaitableTimerExW": (handle, pointer, wintypes.LPCWSTR, dword, dword),
        "SetWaitableTimer": (boolean, handle, ctypes.POINTER(ctypes.c_int64),
                            wintypes.LONG, pointer, pointer, boolean),
        "CreateJobObjectW": (handle, pointer, wintypes.LPCWSTR),
        "SetInformationJobObject": (boolean, handle, ctypes.c_int, pointer, dword),
        "QueryInformationJobObject": (boolean, handle, ctypes.c_int, pointer, dword, pointer),
        "OpenProcess": (handle, dword, boolean, dword),
        "AssignProcessToJobObject": (boolean, handle, handle),
        "TerminateJobObject": (boolean, handle, wintypes.UINT),
        "CloseHandle": (boolean, handle),
    }
    for name, (result, *args) in signatures.items():
        function = getattr(api, name)
        function.restype = result
        function.argtypes = args
    native_signatures = {
        "NtCreateWaitCompletionPacket": (wintypes.LONG, ctypes.POINTER(handle), dword, pointer),
        "NtAssociateWaitCompletionPacket": (
            wintypes.LONG, handle, handle, handle, pointer, pointer, wintypes.LONG,
            ctypes.c_size_t, pointer,
        ),
        "NtCancelWaitCompletionPacket": (wintypes.LONG, handle, ctypes.c_ubyte),
        "RtlNtStatusToDosError": (dword, wintypes.LONG),
    }
    for name, (result, *args) in native_signatures.items():
        function = getattr(native, name, None)
        if function is None:
            raise ctypes.WinError(ERROR_PROC_NOT_FOUND)
        function.restype = result
        function.argtypes = args
        setattr(api, name, function)
    return api


def checked(result):
    if not result:
        raise ctypes.WinError(ctypes.get_last_error())
    return result


def checked_status(api, status):
    if status < 0:
        raise ctypes.WinError(api.RtlNtStatusToDosError(status))


def job_is_empty(api, job):
    info = BasicAccounting()
    checked(api.QueryInformationJobObject(
        job, JOB_BASIC_ACCOUNTING, ctypes.byref(info), ctypes.sizeof(info), None,
    ))
    return info.active_processes == 0


def wait_for_empty_job(api, job, deadline):
    remaining = deadline - time.monotonic()
    while remaining > 0:
        if job_is_empty(api, job):
            return True
        time.sleep(min(POLL_SECONDS, remaining))
        remaining = deadline - time.monotonic()
    return False


def arm_deadline(api, port, timer, packet, deadline):
    checked_status(api, api.NtAssociateWaitCompletionPacket(
        packet, port, timer, DEADLINE_COMPLETION_KEY, None, 0, 0, None,
    ))
    remaining = deadline - time.monotonic()
    max_seconds = (2**63 - 1) // TIMER_TICKS_PER_SECOND
    ticks = math.ceil(min(max(remaining, 0), max_seconds) * TIMER_TICKS_PER_SECOND)
    due_time = ctypes.c_int64(-max(ticks, 1))
    checked(api.SetWaitableTimer(timer, ctypes.byref(due_time), 0, None, None, False))


def wait_for_job_completion(api, job, port, deadline):
    message, key, overlapped = wintypes.DWORD(), ctypes.c_size_t(), ctypes.c_void_p()
    while True:
        wait_ms = int(POLL_SECONDS * 1000) if time.monotonic() < deadline else 0
        received = api.GetQueuedCompletionStatus(
            port, ctypes.byref(message), ctypes.byref(key), ctypes.byref(overlapped), wait_ms,
        )
        if received:
            # Windows queues the timer and job notifications in the order they signal.
            if key.value == DEADLINE_COMPLETION_KEY:
                return False
            if key.value == JOB_COMPLETION_KEY and message.value == JOB_ACTIVE_PROCESS_ZERO:
                return True
        else:
            error = ctypes.get_last_error()
            if error != WAIT_TIMEOUT:
                raise ctypes.WinError(error)
            if wait_ms == 0:
                return False
            if job_is_empty(api, job) and time.monotonic() < deadline:
                return True


def launch(command, status_writer):
    import msvcrt

    handle = msvcrt.get_osfhandle(status_writer)
    os.set_handle_inheritable(handle, True)
    startup = subprocess.STARTUPINFO(lpAttributeList={"handle_list": [handle]})
    return subprocess.Popen(
        [sys.executable, "-I", "-S", "-c", GATED_LAUNCH, str(handle), *command],
        stdin=subprocess.PIPE, startupinfo=startup,
    )


def run(command, deadline):
    api = windows_api()
    job = checked(api.CreateJobObjectW(None, None))
    port = timer = None
    packet = wintypes.HANDLE()
    try:
        limits = ExtendedLimits()
        limits.basic.flags = KILL_ON_JOB_CLOSE
        checked(api.SetInformationJobObject(
            job, JOB_EXTENDED_LIMITS, ctypes.byref(limits), ctypes.sizeof(limits),
        ))
        port = checked(api.CreateIoCompletionPort(-1, None, 0, 1))
        association = CompletionPortAssociation(JOB_COMPLETION_KEY, port)
        checked(api.SetInformationJobObject(
            job, JOB_ASSOCIATE_COMPLETION_PORT, ctypes.byref(association), ctypes.sizeof(association),
        ))
        timer = checked(api.CreateWaitableTimerExW(
            None, None, CREATE_WAITABLE_TIMER_HIGH_RESOLUTION, TIMER_MODIFY_STATE | SYNCHRONIZE,
        ))
        checked_status(api, api.NtCreateWaitCompletionPacket(ctypes.byref(packet), GENERIC_ALL, None))
        arm_deadline(api, port, timer, packet, deadline)
        status_reader, status_writer = os.pipe()
        with os.fdopen(status_reader, "rb") as status:
            try:
                process = launch(command, status_writer)
            finally:
                os.close(status_writer)
            with process.stdin as gate:
                handle = checked(api.OpenProcess(
                    PROCESS_TERMINATE | PROCESS_SET_QUOTA, False, process.pid,
                ))
                try:
                    checked(api.AssignProcessToJobObject(job, handle))
                    if time.monotonic() < deadline:
                        gate.write(b"1")
                finally:
                    api.CloseHandle(handle)
            if wait_for_job_completion(api, job, port, deadline):
                code = process.wait(timeout=CLEANUP_SECONDS)
                if status.read(1):
                    return "runner_error", RUNNER_ERROR_EXIT, "stopped"
                return "completed", code, "stopped"
        checked(api.TerminateJobObject(job, TIMEOUT_EXIT))
        if wait_for_empty_job(api, job, time.monotonic() + CLEANUP_SECONDS):
            return "timed_out", TIMEOUT_EXIT, "stopped"
        return "timed_out", TIMEOUT_EXIT, "unverified"
    finally:
        api.CloseHandle(job)
        if packet.value:
            api.NtCancelWaitCompletionPacket(packet, True)
            api.CloseHandle(packet)
        if timer is not None:
            api.CloseHandle(timer)
        if port is not None:
            api.CloseHandle(port)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, required=True, help="wall-clock seconds")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be finite and positive")
    if len(args.command) < 2 or args.command[0] != "--":
        parser.error("supply a command after --")

    start = time.monotonic()
    status, code, tree = "runner_error", RUNNER_ERROR_EXIT, "unverified"
    if sys.platform != "win32":
        print("Pillow's bundled runner requires Windows", file=sys.stderr)
    else:
        try:
            status, code, tree = run(args.command[1:], start + args.timeout)
        except (OSError, subprocess.TimeoutExpired, KeyboardInterrupt) as error:
            detail = getattr(error, "winerror", None) or getattr(error, "errno", None)
            print(f"Pillow runner error: {type(error).__name__} ({detail})", file=sys.stderr)
        except Exception as error:
            print(f"Pillow runner error: {type(error).__name__}", file=sys.stderr)

    print("\nPILLOW_EXEC " + json.dumps({
        "status": status,
        "exit_code": code,
        "tree": tree,
        "tree_scope": "job",
        "elapsed_ms": round((time.monotonic() - start) * 1000),
    }), file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
