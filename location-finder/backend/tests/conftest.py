"""Isolated Windows Named Pipe integration test fixtures."""

import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import pytest

from app.config import settings


@pytest.fixture
def isolated_pipe(monkeypatch):
    """Use a fresh pipe name in both the test and its subprocesses."""
    name = f"skywatch_test_{uuid4().hex}"
    monkeypatch.setenv("PIPE_NAME", name)
    monkeypatch.setattr(settings, "pipe_name", name)
    return settings.pipe_path


BACKEND_DIRECTORY = Path(__file__).resolve().parents[1]


@contextmanager
def _running_worker():
    """Start a separate Worker process and clean it up."""

    process = subprocess.Popen(
        [sys.executable, "-m", "worker.main"],
        cwd=BACKEND_DIRECTORY,
        env=os.environ.copy(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        yield process
    finally:
        if process.poll() is None:
            process.terminate()

            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


@pytest.fixture
def running_worker(isolated_pipe):
    """Provide a worker context manager using the isolated pipe."""
    return _running_worker
