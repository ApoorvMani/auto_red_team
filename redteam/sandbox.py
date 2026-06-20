"""
The security boundary of the project.

The host agent never runs scanner binaries directly. It hands an image +
argument list to run_in_container(), which executes them inside a
locked-down, ephemeral Docker container. This module knows nothing about
httpx / ffuf / nuclei — it only knows how to run *an* argv safely and
report back. Condensing output for the 4B model happens in the tool layer,
not here.

Hard rules enforced here:
  - argument lists only, never shell=True (no shell metachar parsing)
  - untrusted args land ONLY after the image name -> cannot inject docker flags
  - hard timeout, and on timeout we force-remove the container (killing the
    docker CLI does NOT stop the container it spawned)
  - container is ephemeral (--rm), read-only fs, no caps, no new privileges
"""

from __future__ import annotations

import subprocess
import uuid
from dataclasses import dataclass

from redteam.config import (
    SANDBOX_TIMEOUT,
    SANDBOX_MEMORY,
    SANDBOX_CPUS,
)


@dataclass
class SandboxResult:
    ok: bool            # True iff the binary ran and exited 0 within timeout
    returncode: int     # process exit code (-1 when we never got one)
    stdout: str
    stderr: str
    error: str | None   # set when WE failed it (timeout / docker missing)


def _force_remove(name: str) -> None:
    """Best-effort container cleanup. Never raises."""
    try:
        subprocess.run(
            ["docker", "rm", "-f", name],
            capture_output=True, text=True, timeout=10, check=False,
        )
    except Exception:
        pass


def run_in_container(
    image: str,
    args: list[str],
    *,
    entrypoint: str | None = None,
    timeout: int | None = None,
    memory: str | None = None,
) -> SandboxResult:
    timeout = timeout or SANDBOX_TIMEOUT
    name = f"rt-{uuid.uuid4().hex[:12]}"  # unique handle for cleanup-on-timeout

    docker_flags = [
        "run",
        "--rm",                                  # delete container on exit
        "--name", name,
        "--network", "bridge",                   # scanners need outbound net
        "--memory", memory or SANDBOX_MEMORY,
        "--cpus", SANDBOX_CPUS,
        "--read-only",                           # container fs is read-only...
        "--tmpfs", "/tmp",                        # ...but give tools a scratch /tmp
        "--tmpfs", "/root/.config",   # Go tools (subfinder) write a config on startup
        "--tmpfs", "/root/.cache",    # nuclei/others write cache during scans
        "--cap-drop", "ALL",                     # drop all Linux capabilities
        "--security-opt", "no-new-privileges",
    ]
    if entrypoint is not None:
        docker_flags += ["--entrypoint", entrypoint]

    # STRUCTURE IS THE SECURITY:
    #   docker [docker_flags] IMAGE [args...]
    # `args` is strictly after IMAGE, so a malicious arg like "--privileged"
    # is just a string passed to the in-container binary, not a docker flag.
    cmd = ["docker", *docker_flags, image, *args]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",      # force UTF-8; Windows default cp1252 mangles tool output
            errors="replace",      # never crash on a stray undecodable byte
            timeout=timeout,
            check=False,        # we inspect returncode ourselves
        )
    except subprocess.TimeoutExpired as e:
        _force_remove(name)     # the container may still be running — kill it
        return SandboxResult(
            ok=False, returncode=-1,
            stdout=(e.stdout or ""), stderr=(e.stderr or ""),
            error=f"timeout after {timeout}s",
        )
    except FileNotFoundError:
        return SandboxResult(
            ok=False, returncode=-1, stdout="", stderr="",
            error="docker not found on host PATH",
        )

    return SandboxResult(
        ok=(proc.returncode == 0),
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        error=None,
    )