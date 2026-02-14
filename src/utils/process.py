"""Subprocess utilities for running external commands."""

import logging
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)


def run_command(
    cmd: str,
    timeout: Optional[int] = None,
    check: bool = True,
) -> str:
    """Run a shell command and return its stdout.

    Args:
        cmd: The command string to execute.
        timeout: Optional timeout in seconds.
        check: If True, raise on non-zero exit code.

    Returns:
        The stdout output of the command.

    Raises:
        RuntimeError: If the command fails and check is True.
    """
    logger.debug("Running: %s", cmd)
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if check and result.returncode != 0:
            raise RuntimeError(
                f"Command failed (exit code {result.returncode}):\n"
                f"  cmd: {cmd}\n"
                f"  stderr: {result.stderr.strip()}"
            )
        if result.stderr:
            logger.debug("stderr: %s", result.stderr.strip())
        return result.stdout
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Command timed out after {timeout}s: {cmd}")
