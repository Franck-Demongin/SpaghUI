"""Supervise a managed Basalt server: forward stop signals and die with SpaghUI.

Usage: python basalt_supervisor.py PARENT_PID COMMAND...
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading

POLL_INTERVAL_S = 0.25
STOP_TIMEOUT_S = 20.0


def _terminate(child: subprocess.Popen) -> None:
    if child.poll() is not None:
        return
    try:
        child.terminate()
    except OSError:
        pass
    try:
        child.wait(timeout=STOP_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        try:
            child.kill()
        except OSError:
            pass
        try:
            child.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            pass


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) < 2:
        print("usage: basalt_supervisor.py PARENT_PID COMMAND...", file=sys.stderr)
        return 2
    try:
        parent_pid = int(args[0])
    except ValueError:
        print("basalt_supervisor: PARENT_PID must be an integer", file=sys.stderr)
        return 2
    command = args[1:]
    stop_event = threading.Event()

    def on_signal(signum, frame):  # noqa: ARG001 - signal handler signature
        stop_event.set()

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, on_signal)
        except (ValueError, OSError):
            pass
    try:
        child = subprocess.Popen(command)
    except OSError as exc:
        print(f"basalt_supervisor: launch failed: {exc}", file=sys.stderr)
        return 1
    try:
        while child.poll() is None:
            if stop_event.is_set() or os.getppid() != parent_pid:
                break
            stop_event.wait(POLL_INTERVAL_S)
    finally:
        if child.poll() is None:
            _terminate(child)
    return child.returncode if child.returncode is not None else 0


if __name__ == "__main__":
    raise SystemExit(main())
