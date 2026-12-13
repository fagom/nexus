"""The sandbox itself: output, stdin, errors, timeouts, isolation and caps."""
import asyncio

import pytest

from nexus.runner import Runner

pytestmark = pytest.mark.docker
HELLO = {
    "python": 'print("hello")',
    "go": 'package main\nimport "fmt"\nfunc main() { fmt.Println("hello") }\n',
    "java": 'public class Main { public static void main(String[] a) { System.out.println("hello"); } }\n',
}


def run(lang, code, stdin="", **kw):
    return asyncio.run(Runner().run(lang, code, stdin, **kw))


@pytest.mark.parametrize("lang", ["python", "go", "java"])
def test_hello(lang):
    r = run(lang, HELLO[lang])
    assert r.exit_code == 0 and r.stdout.strip() == "hello", r


def test_stdin_echo():
    assert run("python", "import sys; print(sys.stdin.read().upper())", "abc").stdout.strip() == "ABC"


def test_compile_error_reported():
    r = run("go", "package main\nfunc main() { x := 1 }\n")
    assert r.exit_code != 0 and "declared and not used" in r.stderr


def test_timeout_kills():
    r = run("python", "while True: pass", timeout_s=3)
    assert r.timed_out and r.ms < 10_000


def test_no_network():
    r = run("python", "import socket\nsocket.create_connection(('1.1.1.1', 53), timeout=3)\nprint('connected')")
    assert "connected" not in r.stdout and r.exit_code != 0


def test_output_is_capped():
    r = run("python", "print('x' * 1_000_000)")
    assert r.truncated and len(r.stdout) <= 70_000


def test_cannot_write_outside_tmp():
    r = run("python", "open('/etc/pwned', 'w').write('x')")
    assert r.exit_code != 0
