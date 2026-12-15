"""Run untrusted code in throwaway Docker containers.

One container per run: no network, capped memory/CPU/PIDs, read-only root filesystem, a non-root
user, every capability dropped. The source is passed base64-encoded in an environment variable and
decoded into a tmpfs, so nothing is bind-mounted from the host. Program stdin is piped through.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import time
import uuid
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Awaitable, Callable

import yaml

from nexus.settings import get_settings

log = logging.getLogger("nexus.runner")

MAX_SOURCE = 64 * 1024
MAX_STDIN = 256 * 1024
MAX_OUTPUT = 64 * 1024
MAX_LAB_OUTPUT = 3 * 1024 * 1024     # lab runs carry plot images and trace spans
MARK_PREFIX = "\x1eNEXUS "      # lines a lab sends to the API rather than to the learner
BRIDGE_MARK = (MARK_PREFIX + '{"llm"').encode()

#: Answers one model request from inside a lab (see runner/python-ds/nexus_lab.py).
Bridge = Callable[[dict], Awaitable[dict]]
NOBODY = "65534:65534"


@dataclass(frozen=True)
class Language:
    id: str
    label: str
    image: str
    file: str
    monaco: str
    run: str
    memory: str
    timeout_s: float
    starter: str
    env: dict[str, str] = field(default_factory=dict)
    cache_volume: str | None = None
    build: str | None = None        # directory under runner/ holding this language's Dockerfile
    judge: bool = True              # usable for coding problems
    playground: bool = True         # offered in the playground

    def public(self) -> dict:
        return {"id": self.id, "label": self.label, "monaco": self.monaco, "starter": self.starter,
                "file": self.file, "timeout_s": self.timeout_s, "judge": self.judge,
                "playground": self.playground}


@dataclass
class RunResult:
    stdout: str
    stderr: str
    exit_code: int | None
    ms: int
    timed_out: bool = False
    truncated: bool = False
    error: str | None = None   # the runner itself failed (Docker missing, image not pulled …)

    def dict(self) -> dict:
        return asdict(self)


class RunnerError(Exception):
    pass


@lru_cache
def languages(path: Path | None = None) -> dict[str, Language]:
    path = path or get_settings().runner_dir / "languages.yaml"
    raw = yaml.safe_load(path.read_text())
    return {k: Language(id=k, **v) for k, v in raw.items()}


def _cap(b: bytes, limit: int = MAX_OUTPUT) -> tuple[str, bool]:
    if len(b) > limit:
        return b[:limit].decode("utf-8", "replace") + f"\n… output truncated ({limit // 1024} KB limit)", True
    return b.decode("utf-8", "replace"), False


class Runner:
    def __init__(self, concurrency: int | None = None, runtime: str | None = None, docker: str | None = None):
        s = get_settings()
        self.sem = asyncio.Semaphore(concurrency or s.runner_concurrency)
        self.runtime = s.runner_runtime if runtime is None else runtime
        self.docker = docker or s.docker_bin
        self._volumes_ready: set[str] = set()

    def docker_args(self, lang: Language, name: str, source: str, timeout_s: float) -> list[str]:
        script = f'printf %s "$NEXUS_SRC" | base64 -d > {lang.file} && exec {lang.run}'
        args = [
            self.docker, "run", "--rm", "-i", "--pull", "never", "--name", name,
            "--network", "none",
            "--memory", lang.memory, "--memory-swap", lang.memory,
            "--cpus", "1", "--pids-limit", "128",
            # Code under practice gives way: on a shared server it gets less CPU than other work and is the
            # first thing the kernel kills when memory runs out.
            "--cpu-shares", "256", "--oom-score-adj", "1000",
            "--read-only",
            "--tmpfs", "/tmp:rw,exec,nosuid,size=256m",
            "--tmpfs", "/work:rw,exec,nosuid,size=64m,uid=65534,gid=65534",
            "--workdir", "/work",
            "--user", NOBODY,
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--ulimit", "nofile=256:256",
            "--stop-timeout", "1",
            "-e", "HOME=/tmp", "-e", "TMPDIR=/tmp",
            "-e", f"NEXUS_SRC={base64.b64encode(source.encode()).decode()}",
            "-e", f"NEXUS_TIMEOUT={timeout_s}",
        ]
        if self.runtime:
            args += ["--runtime", self.runtime]
        for k, v in lang.env.items():
            args += ["-e", f"{k}={v}"]
        if lang.cache_volume:
            args += ["-v", f"{lang.cache_volume}:/cache"]
        args += [lang.image, "sh", "-c", script]
        return args

    async def _exec(self, *args: str, stdin: bytes | None = None, timeout: float = 120) -> tuple[int, bytes, bytes]:
        proc = await asyncio.create_subprocess_exec(*args, stdin=asyncio.subprocess.PIPE if stdin is not None else None,
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        out, err = await asyncio.wait_for(proc.communicate(stdin), timeout)
        return proc.returncode or 0, out, err

    async def _ensure_volume(self, lang: Language) -> None:
        """Named cache volumes start root-owned; hand them to the sandbox user once."""
        vol = lang.cache_volume
        if not vol or vol in self._volumes_ready:
            return
        await self._exec(self.docker, "run", "--rm", "-v", f"{vol}:/cache", "--network", "none", lang.image,
                         "sh", "-c", "mkdir -p /cache && chown -R 65534:65534 /cache")
        self._volumes_ready.add(vol)

    async def run(self, language: str, source: str, stdin: str = "", timeout_s: float | None = None,
                  max_output: int = MAX_OUTPUT, bridge: Bridge | None = None) -> RunResult:
        """`bridge` keeps stdin open and answers the model requests the program writes to stdout."""
        result = await self._run_once(language, source, stdin, timeout_s, max_output, bridge)
        if result.error and _TRANSIENT in result.stderr:
            # Docker Desktop sometimes fails to clean up a --rm container ("unable to remove filesystem")
            # and reports it as a start failure. The run itself is safe to repeat.
            log.info("retrying run after transient Docker cleanup error")
            result = await self._run_once(language, source, stdin, timeout_s, max_output, bridge)
        return result

    async def _converse(self, proc, bridge: Bridge) -> tuple[bytes, bytes]:
        out = bytearray()

        async def read_out():
            while line := await proc.stdout.readline():
                at = line.find(BRIDGE_MARK)
                if at < 0:
                    if len(out) <= MAX_LAB_OUTPUT:
                        out.extend(line)
                    continue
                out.extend(line[:at])
                reply = await bridge(json.loads(line[at + len(MARK_PREFIX):])["llm"])
                proc.stdin.write(json.dumps(reply).encode() + b"\n")
                await proc.stdin.drain()

        err = (await asyncio.gather(read_out(), proc.stderr.read()))[1]
        await proc.wait()
        return bytes(out), err

    async def _run_once(self, language: str, source: str, stdin: str, timeout_s: float | None,
                        max_output: int = MAX_OUTPUT, bridge: Bridge | None = None) -> RunResult:
        lang = languages().get(language)
        if lang is None:
            raise RunnerError(f"Unknown language: {language}")
        if len(source.encode()) > MAX_SOURCE:
            raise RunnerError("Source is larger than 64 KB")
        if len(stdin.encode()) > MAX_STDIN:
            raise RunnerError("Input is larger than 256 KB")
        timeout = timeout_s or lang.timeout_s
        name = f"nexus-run-{uuid.uuid4().hex[:12]}"
        async with self.sem:
            try:
                await self._ensure_volume(lang)
            except (OSError, asyncio.TimeoutError) as e:
                log.warning("cache volume setup failed: %s", e)
            args = self.docker_args(lang, name, source, timeout)
            t0 = time.monotonic()
            try:
                proc = await asyncio.create_subprocess_exec(
                    *args, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE, limit=8 * 1024 * 1024)
            except FileNotFoundError:
                return RunResult("", "", None, 0, error="Docker is not installed or not on PATH.")
            timed_out = False
            try:
                talk = self._converse(proc, bridge) if bridge else proc.communicate(stdin.encode())
                out, err = await asyncio.wait_for(talk, timeout)
            except asyncio.TimeoutError:
                timed_out = True
                await self._kill(name)
                try:
                    out, err = await asyncio.wait_for(proc.communicate(), 10)
                except asyncio.TimeoutError:
                    proc.kill()
                    out, err = b"", b""
            ms = int((time.monotonic() - t0) * 1000)
        stdout, t1 = _cap(out, max_output)
        stderr, t2 = _cap(err)
        code = proc.returncode
        result = RunResult(stdout, stderr, None if timed_out else code, ms, timed_out, t1 or t2)
        if code == 125 or (code and "Unable to find image" in stderr and not stdout):
            result.error = _docker_problem(stderr, lang)
        elif code == 137 and not timed_out:
            result.stderr += "\nKilled: the program ran out of memory (limit " + lang.memory + ")."
        if timed_out:
            result.stderr += f"\nTime limit exceeded ({timeout:g} s)."
        return result

    async def _kill(self, name: str) -> None:
        try:
            await self._exec(self.docker, "kill", name, timeout=10)
        except (OSError, asyncio.TimeoutError):
            pass

    async def pull(self, language: str) -> None:
        lang = languages()[language]
        if lang.build:
            code, _, err = await self._exec(self.docker, "build", "-q", "-t", lang.image,
                                            str(get_settings().runner_dir / lang.build), timeout=1800)
            if code:
                raise RunnerError(err.decode()[-1500:])
            return
        code, _, err = await self._exec(self.docker, "pull", lang.image, timeout=900)
        if code:
            raise RunnerError(err.decode()[-500:])

    async def status(self) -> dict:
        """Is Docker up, and which images are present."""
        try:
            code, out, _ = await self._exec(self.docker, "images", "--format", "{{.Repository}}:{{.Tag}}", timeout=15)
        except (FileNotFoundError, asyncio.TimeoutError):
            return {"docker": False, "images": {}}
        have = set(out.decode().split()) if code == 0 else set()
        return {"docker": code == 0, "images": {k: v.image in have for k, v in languages().items()}}


_TRANSIENT = "unable to remove filesystem"


def _docker_problem(stderr: str, lang: Language) -> str:
    if "Cannot connect to the Docker daemon" in stderr or "docker daemon" in stderr.lower():
        return "Docker is not running. Start Docker Desktop and try again."
    if "Unable to find image" in stderr or "pull access denied" in stderr:
        return f"The {lang.label} runtime image ({lang.image}) is not downloaded yet. Run ./nexus runtimes."
    return "The sandbox failed to start: " + stderr.strip()[-300:]
