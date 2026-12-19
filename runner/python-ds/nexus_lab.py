"""In-sandbox support for Nexus hands-on labs.

A lab run is one fresh Python process: earlier cells are replayed silently, then the target cell
runs and its output is shown. Anything that must leave the sandbox (plots, check results, spans,
model requests) is a line starting with MARK on the real stdout, which the API picks out.

Labs use:
    nexus_lab.model(script)     a chat model: scripted here, or your real one in "live" mode
    nexus_lab.embeddings()      small deterministic embeddings (no model download, no network)
    nexus_lab.tracing()         OpenTelemetry tracing of LangChain/LangGraph, with the spans readable
    nexus_lab.repo()            a throwaway git repository with a fixed identity and a clock that ticks
    nexus_lab.nvim(text)        a real headless Neovim holding `text`, driven with keys, commands and Lua
    nexus_lab.keycount(keys)    how many keystrokes a key sequence is, for editing challenges
"""

from __future__ import annotations

import ast
import asyncio
import base64
import contextlib
import hashlib
import inspect
import io
import json
import re
import sys
import traceback
import types
import warnings

MARK = "\x1eNEXUS "
_REAL_OUT = sys.__stdout__
_mode = "sim"
_tracing = None

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=".*FigureCanvasAgg is non-interactive.*")


def _emit(kind: str, value) -> None:
    sys.stdout.flush()
    _REAL_OUT.write(f"{MARK}{json.dumps({kind: value})}\n")
    _REAL_OUT.flush()


# ------------------------------------------------------------------ plots ---

def _show_figures() -> None:
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None:
        return
    for num in plt.get_fignums():
        buf = io.BytesIO()
        plt.figure(num).savefig(buf, format="png", dpi=90, bbox_inches="tight")
        _emit("image", base64.b64encode(buf.getvalue()).decode())
    plt.close("all")


def _close_figures() -> None:
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is not None:
        plt.close("all")


# ----------------------------------------------------------------- models ---

def embeddings(dim: int = 256):
    """Deterministic "bag of words and trigrams" embeddings: similar text gives similar vectors."""
    from langchain_core.embeddings import Embeddings

    class HashEmbeddings(Embeddings):
        def _one(self, text: str) -> list[float]:
            v = [0.0] * dim
            words = re.findall(r"[a-z0-9]+", text.lower())
            grams = [w for w in words] + [w[i:i + 3] for w in words if len(w) > 3 for i in range(len(w) - 2)]
            for g in grams:
                h = int.from_bytes(hashlib.blake2b(g.encode(), digest_size=8).digest(), "big")
                v[h % dim] += 1.0 if (h >> 32) & 1 else -1.0
            norm = sum(x * x for x in v) ** 0.5 or 1.0
            return [x / norm for x in v]

        def embed_documents(self, texts):
            return [self._one(t) for t in texts]

        def embed_query(self, text):
            return self._one(text)

    return HashEmbeddings()


def _tokens(text: str) -> int:
    return max(1, int(len(str(text).split()) * 1.3))


def _build_models():
    """Define the chat model classes on first use, so labs without LangChain start fast."""
    from langchain_core.language_models import BaseChatModel
    from langchain_core.messages import AIMessage, AIMessageChunk, message_to_dict
    from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
    from langchain_core.utils.function_calling import convert_to_openai_tool

    class _Base(BaseChatModel):
        def bind_tools(self, tools, *, tool_choice=None, **kwargs):
            return self.bind(tools=[convert_to_openai_tool(t) for t in tools], tool_choice=tool_choice, **kwargs)

        def _reply(self, messages, **kwargs) -> AIMessage:
            raise NotImplementedError

        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            return ChatResult(generations=[ChatGeneration(message=self._reply(messages, **kwargs))])

        def _stream(self, messages, stop=None, run_manager=None, **kwargs):
            msg = self._reply(messages, **kwargs)
            if msg.tool_calls:
                chunks = [{"name": c["name"], "args": json.dumps(c["args"]), "id": c["id"], "index": i}
                          for i, c in enumerate(msg.tool_calls)]
                yield ChatGenerationChunk(message=AIMessageChunk(
                    content=msg.content, tool_call_chunks=chunks, usage_metadata=msg.usage_metadata))
                return
            parts = re.findall(r"\S+\s*", str(msg.content)) or [""]
            for i, part in enumerate(parts):
                chunk = ChatGenerationChunk(message=AIMessageChunk(
                    content=part, usage_metadata=msg.usage_metadata if i == len(parts) - 1 else None))
                if run_manager:
                    run_manager.on_llm_new_token(part, chunk=chunk)
                yield chunk

    class ScriptedChatModel(_Base):
        """Replies from a script, so agents behave the same way every run.

        Script items: a string (the answer), {"tool": name, "args": {...}} (a tool call),
        a list of those dicts (several calls at once), an AIMessage, or a function
        messages -> item. A function as the whole script is used for every call."""

        script: object
        calls: int = 0

        @property
        def _llm_type(self):
            return "nexus-scripted"

        def _reply(self, messages, **kwargs):
            script = self.script
            if callable(script):
                item = script(messages)
            else:
                if self.calls >= len(script):
                    raise RuntimeError(f"The scripted model has no reply left (it was given {len(script)}). "
                                       "Your code called the model more often than the lab expects.")
                item = script[self.calls]
                if callable(item):
                    item = item(messages)
            self.calls += 1
            if isinstance(item, AIMessage):
                msg = item.model_copy()
            elif isinstance(item, str):
                msg = AIMessage(content=item)
            else:
                items = item if isinstance(item, list) else [item]
                msg = AIMessage(content="", tool_calls=[
                    {"name": t["tool"], "args": t.get("args", {}), "id": f"call_{self.calls}_{i}", "type": "tool_call"}
                    for i, t in enumerate(items)])
            used_in = sum(_tokens(m.content) for m in messages)
            used_out = _tokens(msg.content or json.dumps([c["args"] for c in msg.tool_calls]))
            msg.usage_metadata = {"input_tokens": used_in, "output_tokens": used_out,
                                  "total_tokens": used_in + used_out}
            msg.response_metadata = {"model_name": "nexus-scripted"}
            return msg

    class BridgeChatModel(_Base):
        """Your real model: the request leaves the sandbox on stdout, the reply arrives on stdin.
        The API holds the key and enforces the call and token limits."""

        @property
        def _llm_type(self):
            return "nexus-live"

        def _reply(self, messages, **kwargs):
            _emit("llm", {"messages": [message_to_dict(m) for m in messages],
                          "tools": kwargs.get("tools") or [], "tool_choice": kwargs.get("tool_choice")})
            line = sys.__stdin__.readline()
            reply = json.loads(line) if line else {"error": "No reply from the model bridge."}
            if reply.get("error"):
                raise RuntimeError(reply["error"])
            return AIMessage(content=reply.get("content", ""), tool_calls=reply.get("tool_calls", []),
                             usage_metadata=reply.get("usage"),
                             response_metadata={"model_name": reply.get("model", "live")})

    return ScriptedChatModel, BridgeChatModel


def model(script):
    """The chat model for this run. `script` drives the simulated one; live mode ignores it."""
    scripted, bridge = _build_models()
    return bridge() if _mode == "live" else scripted(script=script)


# -------------------------------------------------------------------- git ---

class GitError(RuntimeError):
    """A git command failed; the message is what git printed."""


class Repo:
    """A throwaway git repository for labs. Real git, no network, deterministic: one identity, no user or
    system config, and a clock that moves one minute per command, so the same steps give the same hashes."""

    EPOCH = 1_700_000_000

    def __init__(self, path: str, bare: bool = False):
        self.path = path
        self.bare = bare
        self._tick = 0

    def _env(self, extra: dict | None = None) -> dict:
        import os

        self._tick += 1
        when = f"{self.EPOCH + 60 * self._tick} +0000"
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/tmp", "LC_ALL": "C",
            "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", "GIT_TERMINAL_PROMPT": "0",
            "GIT_PAGER": "cat", "GIT_EDITOR": "true", "GIT_ADVICE": "0",
            "GIT_AUTHOR_NAME": "Asha Rao", "GIT_AUTHOR_EMAIL": "asha@example.com", "GIT_AUTHOR_DATE": when,
            "GIT_COMMITTER_NAME": "Asha Rao", "GIT_COMMITTER_EMAIL": "asha@example.com", "GIT_COMMITTER_DATE": when,
        }
        env.update(extra or {})
        return env

    def git(self, *args: str, check: bool = True, env: dict | None = None, input: str | None = None, strip: bool = True) -> str:
        """Run `git ...` in the repository and return what it printed. One string is split like a shell would:
        `r.git("commit -m 'add menu'")`. A failing command raises GitError unless check=False."""
        import shlex
        import subprocess

        argv = shlex.split(args[0]) if len(args) == 1 else list(args)
        done = subprocess.run(["git", *argv], cwd=self.path, env=self._env(env), input=input,
                              capture_output=True, text=True)
        if check and done.returncode:
            raise GitError((done.stderr or done.stdout).strip() or f"git {' '.join(argv)} failed")
        out = done.stdout if done.returncode == 0 else done.stdout + done.stderr
        return out.strip() if strip else out.rstrip("\n")

    def write(self, name: str, text: str = "") -> str:
        import os

        full = os.path.join(self.path, name)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)
        return full

    def read(self, name: str) -> str:
        import os

        with open(os.path.join(self.path, name), encoding="utf-8") as f:
            return f.read()

    def commit(self, message: str, files: dict | None = None) -> str:
        """Write `files` ({name: text}), stage everything and commit. With no files, add a line to notes.txt
        so that the commit has something to record. Returns the short hash."""
        if files is None:
            try:
                old = self.read("notes.txt")
            except FileNotFoundError:
                old = ""
            files = {"notes.txt": old + message + "\n"}
        for name, text in files.items():
            self.write(name, text)
        self.git("add", "-A")
        self.git("commit", "-m", message)
        return self.git("rev-parse", "--short", "HEAD")

    def log(self, fmt: str = "%s", *refs: str) -> list[str]:
        """Commit lines, newest first, e.g. r.log("%h %s")."""
        out = self.git("log", f"--format={fmt}", *refs, check=False)
        return out.splitlines() if out and not out.startswith("fatal") else []

    def graph(self) -> str:
        return self.git("log", "--graph", "--oneline", "--decorate", "--all", check=False)

    def status(self) -> list[str]:
        """Short status lines, e.g. ' M a.txt' or '?? new.txt'."""
        return self.git("status", "--porcelain", check=False, strip=False).splitlines()

    def branches(self) -> list[str]:
        return [b.strip().lstrip("* ") for b in self.git("branch", "--format=%(refname:short)").splitlines()]

    def head(self) -> str:
        return self.git("rev-parse", "--short", "HEAD")

    def files(self) -> list[str]:
        """Tracked files in the current commit's index."""
        return self.git("ls-files").splitlines()

    def clone(self, name: str = "clone") -> "Repo":
        """A copy of this repository, with this one as its `origin`."""
        import os

        target = os.path.join(os.path.dirname(self.path), name)
        Repo(os.path.dirname(self.path)).git("clone", "--quiet", self.path, target)
        return Repo(target)

    def rebase_interactive(self, base: str, todo, message: str | None = None) -> str:
        """`git rebase -i base` without an editor. `todo` receives the default list ('pick <hash> <subject>')
        and returns the edited list; `message` is used for a `reword` or `squash`."""
        import os

        lines = [f"pick {h} {s}" for h, s in (l.split(" ", 1) for l in self.git("log", "--reverse", "--format=%h %s", f"{base}..HEAD").splitlines())]
        edited = todo(list(lines))
        script = os.path.join(os.path.dirname(self.path), f".todo-{self._tick}")
        with open(script, "w", encoding="utf-8") as f:
            f.write("\n".join(edited) + "\n")
        env = {"GIT_SEQUENCE_EDITOR": f"cp {script}"}
        if message is not None:
            msg = script + ".msg"
            with open(msg, "w", encoding="utf-8") as f:
                f.write(message + "\n")
            env["GIT_EDITOR"] = f"cp {msg}"
        return self.git("rebase", "-i", base, env=env)

    def __repr__(self) -> str:
        return f"<Repo {self.path}>"


def repo(bare: bool = False, name: str = "repo") -> Repo:
    """A new, empty repository on branch `main` (or a bare one, to act as a remote)."""
    import os
    import tempfile

    root = tempfile.mkdtemp(prefix="nexus-git-")
    path = os.path.join(root, name)
    os.makedirs(path)
    r = Repo(path, bare)
    r.git("init", "--quiet", "-b", "main", *(["--bare"] if bare else []))
    return r


# ----------------------------------------------------------------- neovim ---

class NvimError(Exception):
    """Neovim reported an error (a failed command, or Lua that raised)."""


def _clean(msg: str) -> str:
    """Neovim's message without the RPC wrapper: 'E492: Not an editor command: x'."""
    msg = msg.strip().splitlines()[0] if msg.strip() else "error"
    msg = re.sub(r"^nvim_\w+\(\): ", "", msg)
    msg = re.sub(r"^Error executing lua: (\[string \"[^\"]*\"\]:\d+: )?", "", msg)
    return re.sub(r"^Vim(\(\w+\))?:", "", msg).strip()


class Nvim:
    """A real headless Neovim (no UI, no network) with one buffer, for the editor labs.

    `Nvim("text")` starts with no configuration (like `nvim -u NONE`). Pass `config={"init.lua": "...",
    "lua/mod.lua": "..."}` to start with a configuration directory instead, `data={...}` for files under the
    data directory (packages go in "site/pack/<name>/start/<plugin>/..."), and `files={"a.txt": "..."}` for the
    working directory. Positions follow what the ruler shows: lines and columns count from 1."""

    def __init__(self, text: str = "", *, config: dict | None = None, data: dict | None = None,
                 files: dict | None = None, ft: str | None = None):
        import atexit
        import os
        import tempfile

        import pynvim

        self.root = tempfile.mkdtemp(prefix="nexus-nvim-")
        self.dir = os.path.join(self.root, "work")
        cfg = os.path.join(self.root, "config", "nvim")
        dat = os.path.join(self.root, "data", "nvim")
        for d in (self.dir, cfg, dat):
            os.makedirs(d, exist_ok=True)
        for base, tree in ((cfg, config), (dat, data), (self.dir, files)):
            for name, body in (tree or {}).items():
                full = os.path.join(base, name)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as f:
                    f.write(body)
        env = dict(os.environ, HOME=self.root, LC_ALL="C.UTF-8", TERM="xterm-256color",
                   XDG_CONFIG_HOME=os.path.join(self.root, "config"), XDG_DATA_HOME=os.path.join(self.root, "data"),
                   XDG_STATE_HOME=os.path.join(self.root, "state"), XDG_CACHE_HOME=os.path.join(self.root, "cache"))
        argv = ["nvim", "--embed", "--headless", "-i", "NONE", "-n"] + ([] if config is not None else ["-u", "NONE"])
        old, here = os.environ.copy(), os.getcwd()
        os.environ.update(env)
        try:
            os.chdir(self.dir)  # the editor starts in the working directory; this process goes back at once
            self._nv = pynvim.attach("child", argv=argv)
        finally:
            os.chdir(here)
            os.environ.clear()
            os.environ.update(old)
        atexit.register(self.close)
        self._nv.command("set noswapfile nomore shortmess+=I")
        if ft:
            self._nv.command(f"setfiletype {ft}")
        self.set_text(text)

    # --- the buffer ---
    def set_text(self, text: str) -> None:
        """Replace the whole buffer, put the cursor at 1,1 and mark the buffer unmodified."""
        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        buf = self._nv.current.buffer
        buf[:] = lines or [""]
        self._nv.current.window.cursor = (1, 0)
        self._nv.command("set nomodified")

    @property
    def lines(self) -> list[str]:
        return list(self._nv.current.buffer[:])

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    @property
    def cursor(self) -> tuple[int, int]:
        """(line, column) of the cursor, both from 1, as the ruler shows them."""
        row, col = self._nv.current.window.cursor
        return row, col + 1

    @property
    def mode(self) -> str:
        return self._nv.api.get_mode()["mode"]

    @property
    def modified(self) -> bool:
        return bool(self._nv.eval("&modified"))

    # --- driving it ---
    def keys(self, keys: str) -> "Nvim":
        """Type keys as if at the keyboard, in Neovim's notation: `ciwnew<Esc>`, `<C-v>jj$A;<Esc>`, `5dd`.
        Mappings apply. Returns self so calls chain."""
        nv = self._nv
        nv.command("let v:errmsg = ''")
        nv.feedkeys(nv.replace_termcodes(keys, True, False, True), "tx", False)
        err = nv.vvars["errmsg"]
        if err:
            raise NvimError(_clean(err))
        return self

    def press(self, keys: str) -> "Nvim":
        """Like keys(), but leaves the editor exactly where the keys left it: after `i` it is still in Insert
        mode, after `d` an operator is pending. Use it to look at modes; use keys() to run a whole edit."""
        nv = self._nv
        nv.input(nv.replace_termcodes(keys, True, False, True))
        nv.eval("1")  # a round trip, so that the editor has handled the keys before we look
        return self

    def cmd(self, command: str) -> str:
        """Run an Ex command (without the colon) and return what it printed."""
        try:
            return self._nv.api.exec2(command, {"output": True}).get("output", "")
        except Exception as exc:
            raise NvimError(_clean(str(exc))) from None

    def eval(self, expr: str):
        """Evaluate a Vimscript expression, e.g. eval("line('$')") or eval("getreg('a')")."""
        try:
            return self._nv.eval(expr)
        except Exception as exc:
            raise NvimError(_clean(str(exc))) from None

    def lua(self, code: str, *args):
        """Run Lua and return its value (`return ...`); the arguments arrive as `...`."""
        try:
            return self._nv.exec_lua(code, *args)
        except Exception as exc:
            raise NvimError(_clean(str(exc))) from None

    def reg(self, name: str = '"') -> str:
        """The text in a register."""
        return self._nv.funcs.getreg(name)

    def mark(self, name: str) -> tuple[int, int]:
        """(line, column) of a mark, from 1; (0, 0) if it is not set."""
        _, line, col, _ = self._nv.funcs.getpos(f"'{name}")
        return line, col

    def get_option(self, name: str):
        return self._nv.eval(f"&{name}")

    def write(self, name: str, text: str) -> str:
        """Write a file in the working directory (outside the editor) and return its path."""
        import os

        full = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)
        return full

    def read(self, name: str) -> str:
        import os

        with open(os.path.join(self.dir, name), encoding="utf-8") as f:
            return f.read()

    def close(self) -> None:
        try:
            self._nv.close()
        except Exception:
            pass

    def __repr__(self) -> str:
        return f"<Nvim {self.lines[:2]}...>" if len(self.lines) > 2 else f"<Nvim {self.lines}>"


def keycount(keys: str) -> int:
    """How many keys a sequence is in Neovim's notation: `<Esc>` and `<C-v>` count as one each."""
    return len(re.findall(r"<[^<>\s]+>|.", keys, re.S))


def nvim(text: str = "", **kwargs) -> Nvim:
    """A headless Neovim holding `text`. See Nvim for the options."""
    return Nvim(text, **kwargs)


# A tiny language server for the LSP labs, so that nothing needs a download. Write it into the working
# directory (`files={"server.py": nexus_lab.TODO_LSP_SERVER}`) and start it with `python3 server.py`.
# It talks JSON-RPC over stdio like any real server and offers: diagnostics (a warning on every TODO),
# hover (the word and its length), go to definition (`function x`, `def x`, `local x =` or `x =`), and
# whole-file formatting (trailing whitespace removed).
TODO_LSP_SERVER = r"""
import json
import re
import sys


def read():
    headers = {}
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return None
        line = line.strip()
        if not line:
            break
        key, value = line.decode().split(":", 1)
        headers[key.lower()] = value.strip()
    return json.loads(sys.stdin.buffer.read(int(headers["content-length"])))


def send(obj):
    data = json.dumps(obj).encode()
    sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n" % len(data) + data)
    sys.stdout.buffer.flush()


docs = {}


def publish(uri):
    found = []
    for i, line in enumerate(docs[uri].split("\n")):
        j = line.find("TODO")
        if j >= 0:
            found.append({"range": {"start": {"line": i, "character": j}, "end": {"line": i, "character": j + 4}},
                          "severity": 2, "message": "TODO found", "source": "todo-ls"})
    send({"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics", "params": {"uri": uri, "diagnostics": found}})


def word_at(uri, pos):
    line = docs[uri].split("\n")[pos["line"]]
    for m in re.finditer(r"\w+", line):
        if m.start() <= pos["character"] <= m.end():
            return m.group()
    return None


while True:
    msg = read()
    if msg is None:
        break
    method, params = msg.get("method"), msg.get("params", {})
    if method == "initialize":
        send({"jsonrpc": "2.0", "id": msg["id"], "result": {"capabilities": {
            "textDocumentSync": 1, "hoverProvider": True, "definitionProvider": True,
            "documentFormattingProvider": True}}})
    elif method == "textDocument/didOpen":
        d = params["textDocument"]
        docs[d["uri"]] = d["text"]
        publish(d["uri"])
    elif method == "textDocument/didChange":
        uri = params["textDocument"]["uri"]
        docs[uri] = params["contentChanges"][-1]["text"]
        publish(uri)
    elif method == "textDocument/hover":
        uri = params["textDocument"]["uri"]
        w = word_at(uri, params["position"])
        result = {"contents": {"kind": "plaintext", "value": "%s (%d chars)" % (w, len(w))}} if w else None
        send({"jsonrpc": "2.0", "id": msg["id"], "result": result})
    elif method == "textDocument/definition":
        uri = params["textDocument"]["uri"]
        w = word_at(uri, params["position"])
        result = None
        if w:
            pat = re.compile(r"(function|def)\s+%s\b|^\s*(local\s+)?%s\s*=" % (re.escape(w), re.escape(w)))
            for i, line in enumerate(docs[uri].split("\n")):
                m = pat.search(line)
                if m:
                    c = line.find(w, m.start())
                    result = {"uri": uri, "range": {"start": {"line": i, "character": c}, "end": {"line": i, "character": c + len(w)}}}
                    break
        send({"jsonrpc": "2.0", "id": msg["id"], "result": result})
    elif method == "textDocument/formatting":
        text = docs[params["textDocument"]["uri"]]
        new = "\n".join(l.rstrip() for l in text.split("\n"))
        n = len(text.split("\n"))
        send({"jsonrpc": "2.0", "id": msg["id"], "result": [
            {"range": {"start": {"line": 0, "character": 0}, "end": {"line": n, "character": 0}}, "newText": new}]})
    elif method == "shutdown":
        send({"jsonrpc": "2.0", "id": msg["id"], "result": None})
    elif method == "exit":
        break
    elif "id" in msg:
        send({"jsonrpc": "2.0", "id": msg["id"], "result": None})
"""


# ---------------------------------------------------------------- tracing ---

class Tracing:
    def __init__(self):
        from openinference.instrumentation.langchain import LangChainInstrumentor
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

        self.exporter = InMemorySpanExporter()
        self.provider = TracerProvider(resource=Resource.create({"service.name": "nexus-lab"}))
        self.provider.add_span_processor(SimpleSpanProcessor(self.exporter))
        LangChainInstrumentor().instrument(tracer_provider=self.provider)
        self.tracer = self.provider.get_tracer("nexus-lab")

    def spans(self) -> list:
        """Finished spans, oldest first. Each has .name, .attributes, .parent, .start_time, .end_time."""
        return sorted(self.exporter.get_finished_spans(), key=lambda s: s.start_time)

    def clear(self) -> None:
        self.exporter.clear()

    def tree(self) -> str:
        spans = self.spans()
        ids = {s.context.span_id for s in spans}
        kids: dict = {}
        for s in spans:
            parent = s.parent.span_id if s.parent and s.parent.span_id in ids else None
            kids.setdefault(parent, []).append(s)
        out: list[str] = []

        def walk(parent, depth):
            for s in kids.get(parent, []):
                kind = s.attributes.get("openinference.span.kind", "")
                out.append(f"{'  ' * depth}{s.name}{f'  [{kind}]' if kind else ''}")
                walk(s.context.span_id, depth + 1)

        walk(None, 0)
        return "\n".join(out)


def tracing() -> Tracing:
    global _tracing
    if _tracing is None:
        _tracing = Tracing()
    return _tracing


def _send_spans() -> None:
    if _tracing is None or not (spans := _tracing.spans()):
        return
    from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans

    _emit("spans", base64.b64encode(encode_spans(spans).SerializeToString()).decode())


# ----------------------------------------------------------------- runner ---

def _execute(source: str, name: str, ns: dict, loop: asyncio.Runner, show_last: bool) -> None:
    """Run one cell. Like a notebook: top-level await works and a final expression is printed."""
    flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
    tree = ast.parse(source, name)
    last = tree.body.pop() if show_last and tree.body and isinstance(tree.body[-1], ast.Expr) else None

    def run(code):
        value = eval(code, ns)
        if code.co_flags & inspect.CO_COROUTINE:
            async def wait():
                return await value
            value = loop.run(wait())
        return value

    run(compile(tree, name, "exec", flags=flags))
    if last is not None and not source.rstrip().endswith(";"):
        value = run(compile(ast.Expression(last.value), name, "eval", flags=flags))
        if value is not None:
            print(repr(value))


def _report(error: BaseException) -> None:
    """A traceback with only the learner's frames (and the error itself)."""
    if isinstance(error, SyntaxError):
        print("".join(traceback.format_exception_only(error)), end="", file=sys.stderr)
        return
    frames = [f for f in traceback.extract_tb(error.__traceback__)
              if f.filename.startswith(("cell ", "your code", "check", "earlier task"))]
    if frames:
        print("Traceback:", file=sys.stderr)
        for f in frames:
            print(f"  {f.filename}, line {f.lineno}, in {f.name}", file=sys.stderr)
    print("".join(traceback.format_exception_only(error)), end="", file=sys.stderr)


def _run(payload: str) -> None:
    global _mode
    cfg = json.loads(payload)
    _mode = cfg.get("mode", "sim")
    # Cells share one module namespace, registered so dataclasses, pickling and typing can find it.
    main = types.ModuleType("__main__")
    sys.modules["__main__"] = main
    ns = main.__dict__
    every = [b["src"] for b in cfg["blocks"]] + [cfg.get("check") or ""]
    if any("matplotlib" in s or ".plot" in s for s in every):
        import matplotlib.pyplot as plt

        plt.show = lambda *a, **k: _show_figures()

    with asyncio.Runner() as loop:
        *earlier, target = cfg["blocks"]
        for block in earlier:
            quiet = io.StringIO()
            try:
                with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                    _execute(block["src"], block["name"], ns, loop, show_last=False)
            except BaseException as e:  # noqa: BLE001 - whatever happened, the learner needs to see it
                print(f"An earlier part ({block['name']}) failed, so this one did not run.", file=sys.stderr)
                _report(e)
                sys.exit(1)
        _close_figures()
        if cfg.get("trace"):
            if any("langchain" in s or "langgraph" in s or "deepagents" in s or "nexus_lab.model" in s for s in every):
                tracing()
        if _tracing is not None:
            _tracing.clear()
        failed = False
        try:
            _execute(target["src"], target["name"], ns, loop, show_last=True)
            _show_figures()
        except SystemExit:
            raise
        except BaseException as e:  # noqa: BLE001
            failed = True
            _report(e)
        if cfg.get("trace"):
            _send_spans()
        if cfg.get("check") is not None:
            _check(cfg["check"], ns, loop, failed)
        if failed:
            sys.exit(1)


def _check(source: str, ns: dict, loop: asyncio.Runner, failed: bool) -> None:
    if failed:
        _emit("result", {"passed": False, "message": "Your code raised an error before it could be checked."})
        return
    ns["OUTPUT"] = None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _execute(source, "check", ns, loop, show_last=False)
    except AssertionError as e:
        _emit("result", {"passed": False, "message": str(e) or "A check did not pass."})
    except BaseException as e:  # noqa: BLE001
        _emit("result", {"passed": False, "message": f"{type(e).__name__}: {e}"[:600]})
    else:
        _emit("result", {"passed": True, "message": "All checks passed."})
