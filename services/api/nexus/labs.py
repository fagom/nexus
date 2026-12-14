"""Hands-on labs: one `.lab.py` file each, parsed into notes, code cells and checked tasks.

    # %% [lab] 25 | Cosine similarity            minutes | title
    # One or more lines of introduction (markdown, as comments).
    # %% [md]                                    more notes
    # %%                                         a runnable code cell
    # %% [task] Write the function               a task: its statement, then in order
    # %% [starter]                               code the learner starts from
    # %% [hint]                                  optional, repeatable
    # %% [solution]
    # %% [check]                                 asserts run after the learner's code

A project is the same file with several tasks. Files live next to their lesson:
content/<track>/<module>/<slug>.lab.py, or _project.lab.py for a module project.

Java labs are `<slug>.lab.java`, with the same markers written `// %%`. Every code cell is a complete
program with a `class Main`. A task's check is a `class Check` with a `main` that calls
`Expect.that(...)` or `Expect.equal(...)`. Sources go in package `lab`; top-level types are not public.
"""

from __future__ import annotations

import ast
import base64
import json
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from nexus.runner import MARK_PREFIX

#: language → (comment prefix, sandbox runtime)
LANGUAGES = {"python": ("#", "python-ds"), "java": ("//", "java-lab")}
_HEADERS = {lang: re.compile(rf"^{c} %%(?:\s*\[(\w+)\])?\s*(.*)$") for lang, (c, _) in LANGUAGES.items()}
_PARTS = ("starter", "hint", "solution", "check")


class LabError(ValueError):
    pass


def _uncomment(lines: list[str], mark: str) -> str:
    return "\n".join(ln[len(mark) + 1:] if ln.startswith(mark + " ") else ln.removeprefix(mark) for ln in lines).strip()


def _code(lines: list[str]) -> str:
    return "\n".join(lines).strip("\n")


def parse(text: str, where: str = "lab", language: str = "python") -> dict:
    """{"title", "minutes", "items": [md | code | task]} — tasks carry starter, hints, solution, check."""
    mark = LANGUAGES[language][0]
    sections: list[tuple[str, str, list[str]]] = []
    for line in text.splitlines():
        m = _HEADERS[language].match(line)
        if m:
            sections.append((m.group(1) or "code", m.group(2).strip(), []))
        elif sections:
            sections[-1][2].append(line)
        elif line.strip() and not line.startswith(mark):
            raise LabError(f"{where}: code before the first '# %%' marker")
    if not sections or sections[0][0] != "lab":
        raise LabError(f"{where}: the first section must be '# %% [lab] minutes | title'")

    minutes, _, title = sections[0][1].partition("|")
    if not title.strip() or not minutes.strip().isdigit():
        raise LabError(f"{where}: header must be '# %% [lab] minutes | title'")
    items: list[dict] = []
    if intro := _uncomment(sections[0][2], mark):
        items.append({"type": "md", "text": intro})
    task: dict | None = None
    for kind, arg, lines in sections[1:]:
        if kind in _PARTS:
            if task is None:
                raise LabError(f"{where}: [{kind}] outside a task")
            if kind == "hint":
                task["hints"].append(_uncomment(lines, mark))
            else:
                task[kind] = _code(lines)
            continue
        task = None
        if kind == "md":
            items.append({"type": "md", "text": _uncomment(lines, mark)})
        elif kind == "code":
            items.append({"type": "code", "code": _code(lines)})
        elif kind == "task":
            task = {"type": "task", "title": arg, "text": _uncomment(lines, mark), "hints": []}
            items.append(task)
        else:
            raise LabError(f"{where}: unknown section [{kind}]")

    tasks = [i for i in items if i["type"] == "task"]
    if not tasks:
        raise LabError(f"{where}: a lab needs at least one [task]")
    for t in tasks:
        missing = [p for p in ("starter", "solution", "check") if not t.get(p)]
        if missing or not t["title"] or not t["text"]:
            raise LabError(f"{where}: task {t['title']!r} is missing {missing or 'a title or statement'}")
    for i in items:
        for key in ("code", "starter", "solution", "check"):
            if i.get(key) and language == "python":
                try:
                    compile(i[key], f"{where}:{key}", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
                except SyntaxError as e:
                    raise LabError(f"{where}: {key} does not compile: {e}") from e
    if language == "java":
        for i in items:
            if i["type"] == "code" and not _MAIN.search(i["code"]):
                raise LabError(f"{where}: every Java code cell needs a main method")
            if i["type"] == "task" and "class Check" not in i["check"]:
                raise LabError(f"{where}: task {i['title']!r}: the check must declare class Check")
    return {"title": title.strip(), "minutes": int(minutes), "language": language, "items": items}


def add_brief(lab: dict, text: str, where: str = "brief") -> None:
    """`<slug>.brief.md`: what the lab is about, then a fuller statement per task under `## Task <n>`."""
    intro, *sections = re.split(r"^## Task (\d+)[^\S\n]*$", text, flags=re.MULTILINE)
    lab["brief"] = intro.strip()
    tasks = [i for i in lab["items"] if i["type"] == "task"]
    for number, statement in zip(sections[0::2], sections[1::2]):
        if not 1 <= int(number) <= len(tasks):
            raise LabError(f"{where}: task {number}, but the lab has {len(tasks)}")
        tasks[int(number) - 1]["text"] = statement.strip()


def load(root: Path, tracks) -> dict[str, dict]:
    """Every lab under content/, keyed by lesson id (or '<module id>/_project'), in teaching order."""
    out: dict[str, dict] = {}
    found = {p for ext in ("py", "java") for p in root.glob(f"*/*/*.lab.{ext}")}
    for t in tracks:
        for m in t.modules:
            mid = f"{t.id}/{m.slug}"
            for slug in [*m.lessons, "_project"]:
                for ext, language in (("py", "python"), ("java", "java")):
                    p = root / t.id / m.slug / f"{slug}.lab.{ext}"
                    if p not in found:
                        continue
                    if f"{mid}/{slug}" in out:
                        raise LabError(f"{mid}/{slug} has both a Python and a Java lab")
                    found.discard(p)
                    source = p.read_text(encoding="utf-8")
                    # Hand-written extra tasks. Kept apart so regenerating the lab keeps them.
                    harder = p.with_name(f"{slug}.harder.{ext}")
                    if harder.exists():
                        source = f"{source.rstrip()}\n{harder.read_text(encoding='utf-8')}"
                    lab = parse(source, f"{mid}/{slug}.lab.{ext}", language)
                    # Kept apart for the same reason.
                    brief = p.with_name(f"{slug}.brief.md")
                    if brief.exists():
                        add_brief(lab, brief.read_text(encoding="utf-8"), f"{mid}/{slug}.brief.md")
                    lab["module_id"] = mid
                    lab["lesson_id"] = None if slug == "_project" else f"{mid}/{slug}"
                    out[f"{mid}/{slug}"] = lab
    if found:
        raise LabError(f"lab files with no lesson in tracks.yaml: {sorted(str(p.relative_to(root)) for p in found)}")
    return out


# ------------------------------------------------------------ programs ----

_MAIN = re.compile(r"\bstatic\s+void\s+main\s*\(")
_PUBLIC_TYPE = re.compile(r"^\s*public\s+(?:(?:final|abstract|sealed)\s+)*(?:class|record|interface|enum)\s+(\w+)", re.M)

_EXPECT = """package lab;

final class Expect {
    static void that(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }
    static void equal(Object expected, Object actual, String message) {
        if (!java.util.Objects.equals(expected, actual))
            throw new AssertionError(message + " (expected " + expected + ", got " + actual + ")");
    }
}
"""

# Runs the hidden check and tells the API how it went.
_GRADE = r"""package lab;

final class Grade {
    public static void main(String[] args) {
        try {
            Check.main(new String[0]);
            report(true, "All checks passed.");
        } catch (AssertionError e) {
            report(false, e.getMessage() == null ? "A check did not pass." : e.getMessage());
        } catch (Throwable t) {
            t.printStackTrace();
            report(false, t.getClass().getSimpleName() + ": " + t.getMessage());
        }
        System.exit(0);
    }
    static void report(boolean passed, String message) {
        var text = new StringBuilder();
        for (char c : message.substring(0, Math.min(600, message.length())).toCharArray()) {
            if (c == '"' || c == '\\') text.append('\\').append(c);
            else if (c < ' ') text.append(' ');
            else text.append(c);
        }
        System.out.println();
        System.out.println("\u001eNEXUS {\"result\":{\"passed\":" + passed + ",\"message\":\"" + text + "\"}}");
        System.out.flush();
    }
}
"""


#: Extra jar folders in the sandbox image, and what in the source asks for them.
_JAR_GROUPS = {
    "/opt/security/*": ("org.springframework.security",),
    "/opt/data/*": ("org.springframework.jdbc", "org.springframework.data", "org.springframework.transaction",
                    "jakarta.persistence", "javax.sql", "org.h2"),
}


def java_program(source: str, check: str | None = None) -> str:
    """A shell script that writes the sources, compiles them and runs `Main`, or the check.

    Each source keeps its own file, and `package lab;` shares its first line, so compiler errors
    point at the line the learner sees."""
    public = _PUBLIC_TYPE.search(source)
    name = public.group(1) if public else ("Main" if _MAIN.search(source) else "Solution")
    files = {f"{name}.java": "package lab; " + source}
    if check is not None:
        files |= {"Check.java": "package lab; " + check, "Expect.java": _EXPECT, "Grade.java": _GRADE}
    end = "NEXUS_" + secrets.token_hex(8)
    script = ["mkdir -p src/lab out"]
    for path, body in files.items():
        script.append(f"cat > src/lab/{path} <<'{end}'\n{body}\n{end}")
    both = source + (check or "")
    jars = ":".join(["/opt/libs/*", *(d for d, hints in _JAR_GROUPS.items() if any(h in both for h in hints))])
    jvm = "-XX:+UseSerialGC -XX:TieredStopAtLevel=1 -Xshare:auto"
    compile_ = "javac -J-XX:+UseSerialGC -J-XX:TieredStopAtLevel=1 -parameters -proc:none -d out -cp '" + jars + "' src/lab/*.java"
    failed = 'printf \'\\036NEXUS {"result":{"passed":false,"message":"The code did not compile."}}\\n\'' if check is not None else ":"
    script.append(f"{compile_} || {{ {failed}; exit 1; }}")
    if check is not None:
        script.append(f"exec java {jvm} -cp 'out:{jars}' lab.Grade")
    elif _MAIN.search(source):
        script.append(f"exec java {jvm} -cp 'out:{jars}' lab.{name}")
    else:
        script.append("echo 'Compiled. Press Check to test it.'")
    return "\n".join(script) + "\n"


def request(lab: dict, index: int, code: dict[int, str], *, check: bool = False, mode: str = "sim",
            trace: bool = False) -> tuple[str, str]:
    """(sandbox runtime, program) for running or checking item `index`."""
    language = lab.get("language", "python")
    runtime = LANGUAGES[language][1]
    items = lab["items"]
    expect = items[index].get("check") if check and 0 <= index < len(items) else None
    if language == "java":
        if not 0 <= index < len(items) or items[index]["type"] == "md":
            raise LabError("that item cannot be run")
        source = code.get(index, items[index].get("code") or items[index].get("starter"))
        return runtime, java_program(source, expect)
    return runtime, program(blocks_until(lab, index, code), mode=mode, trace=trace, check=expect)


def blocks_until(lab: dict, index: int, code: dict[int, str]) -> list[dict]:
    """The sources a run of item `index` needs: every earlier cell, then the item itself.

    `code` holds the learner's edits by item index. An earlier task uses the learner's code when
    given (they passed it), otherwise the reference solution, so later work never builds on a gap."""
    items = lab["items"]
    if not 0 <= index < len(items) or items[index]["type"] == "md":
        raise LabError("that item cannot be run")
    blocks, n = [], 0
    for i, item in enumerate(items[: index + 1]):
        if item["type"] == "code":
            n += 1
            blocks.append({"name": f"cell {n}", "src": code.get(i, item["code"])})
        elif item["type"] == "task":
            if i == index:
                blocks.append({"name": "your code", "src": code.get(i, item["starter"])})
            else:
                blocks.append({"name": f"earlier task '{item['title']}'", "src": code.get(i, item["solution"])})
    return blocks


def program(blocks: list[dict], *, mode: str = "sim", trace: bool = False, check: str | None = None) -> str:
    payload = json.dumps({"blocks": blocks, "mode": mode, "trace": trace, "check": check})
    return f"import nexus_lab\nnexus_lab._run({payload!r})\n"


@dataclass
class Output:
    stdout: str
    images: list[str]
    result: dict | None
    spans: list[bytes]


def split_output(stdout: str) -> Output:
    """Separate what the program printed from the lines meant for the API."""
    text, images, spans, result = [], [], [], None
    for line in stdout.split("\n"):
        at = line.find(MARK_PREFIX)
        if at < 0:
            text.append(line)
            continue
        if at:
            text.append(line[:at])
        try:
            msg = json.loads(line[at + len(MARK_PREFIX):])
        except json.JSONDecodeError:  # cut off by the output limit
            continue
        if "image" in msg:
            images.append(msg["image"])
        elif "result" in msg:
            result = msg["result"]
        elif "spans" in msg:
            spans.append(base64.b64decode(msg["spans"]))
    return Output("\n".join(text), images, result, spans)
