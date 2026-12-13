"""LeetCode-style judge.

A problem declares a typed signature (a function, or a class with a constructor and methods for
design problems). For each language we *generate* a harness around the learner's code: it reads
every test case as JSON from stdin, decodes the arguments into native types, calls the solution,
and prints one marker line per test with the JSON-encoded result and the time it took. The host
compares results (exact, unordered, float tolerance …), so the harnesses stay dumb.

Everything runs in one sandboxed container per submission (see nexus.runner).
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from typing import Any

from nexus.runner import RunResult, Runner

MARK = "@@NEXUS@@"

# --------------------------------------------------------------- types ----

SCALARS = {"int", "long", "double", "bool", "string", "char"}
TYPES = SCALARS | {
    "int[]", "long[]", "double[]", "bool[]", "string[]", "char[]",
    "int[][]", "string[][]", "char[][]",
    "list<int>", "list<string>", "list<list<int>>", "list<list<string>>",
    "ListNode", "TreeNode", "void",
}

PY = {
    "int": "int", "long": "int", "double": "float", "bool": "bool", "string": "str", "char": "str",
    "int[]": "List[int]", "long[]": "List[int]", "double[]": "List[float]", "bool[]": "List[bool]",
    "string[]": "List[str]", "char[]": "List[str]", "int[][]": "List[List[int]]",
    "string[][]": "List[List[str]]", "char[][]": "List[List[str]]",
    "list<int>": "List[int]", "list<string>": "List[str]", "list<list<int>>": "List[List[int]]",
    "list<list<string>>": "List[List[str]]", "ListNode": "Optional[ListNode]",
    "TreeNode": "Optional[TreeNode]", "void": "None",
}

GO = {
    "int": "int", "long": "int64", "double": "float64", "bool": "bool", "string": "string", "char": "byte",
    "int[]": "[]int", "long[]": "[]int64", "double[]": "[]float64", "bool[]": "[]bool", "string[]": "[]string",
    "char[]": "[]byte", "int[][]": "[][]int", "string[][]": "[][]string", "char[][]": "[][]byte",
    "list<int>": "[]int", "list<string>": "[]string", "list<list<int>>": "[][]int",
    "list<list<string>>": "[][]string", "ListNode": "*ListNode", "TreeNode": "*TreeNode", "void": "",
}

JAVA = {
    "int": "int", "long": "long", "double": "double", "bool": "boolean", "string": "String", "char": "char",
    "int[]": "int[]", "long[]": "long[]", "double[]": "double[]", "bool[]": "boolean[]", "string[]": "String[]",
    "char[]": "char[]", "int[][]": "int[][]", "string[][]": "String[][]", "char[][]": "char[][]",
    "list<int>": "List<Integer>", "list<string>": "List<String>", "list<list<int>>": "List<List<Integer>>",
    "list<list<string>>": "List<List<String>>", "ListNode": "ListNode", "TreeNode": "TreeNode", "void": "void",
}

JAVA_DEC = {
    "int": "J.i", "long": "J.l", "double": "J.d", "bool": "J.b", "string": "J.s", "char": "J.c",
    "int[]": "J.ia", "long[]": "J.la", "double[]": "J.da", "bool[]": "J.ba", "string[]": "J.sa", "char[]": "J.ca",
    "int[][]": "J.ia2", "string[][]": "J.sa2", "char[][]": "J.ca2", "list<int>": "J.il", "list<string>": "J.sl",
    "list<list<int>>": "J.il2", "list<list<string>>": "J.sl2", "ListNode": "J.ln", "TreeNode": "J.tn",
}

# Go: types json.Unmarshal handles directly; the rest go through helpers in the harness.
GO_SPECIAL_DEC = {"char": "decChar", "char[]": "decChars", "char[][]": "decChars2",
                  "ListNode": "decList", "TreeNode": "decTree"}
GO_SPECIAL_ENC = {"char": "encChar", "char[]": "encChars", "char[][]": "encChars2",
                  "ListNode": "encList", "TreeNode": "encTree"}


@dataclass
class Param:
    name: str
    type: str


@dataclass
class Method:
    name: str
    params: list[Param]
    returns: str = "void"


@dataclass
class Signature:
    function: str | None = None
    params: list[Param] = field(default_factory=list)
    returns: str = "void"
    #: For in-place problems (returns void): which parameter holds the answer after the call.
    output_param: str | None = None
    cls: str | None = None
    constructor: list[Param] = field(default_factory=list)
    methods: list[Method] = field(default_factory=list)

    @staticmethod
    def parse(raw: dict) -> "Signature":
        def ps(items):
            out = [Param(p["name"], p["type"]) for p in items or []]
            for p in out:
                if p.type not in TYPES or p.type == "void":
                    raise ValueError(f"Unsupported parameter type {p.type!r}")
            return out

        if "class" in raw:
            return Signature(cls=raw["class"], constructor=ps(raw.get("constructor")),
                             methods=[Method(m["name"], ps(m.get("params")), m.get("returns", "void"))
                                      for m in raw["methods"]])
        sig = Signature(function=raw["function"], params=ps(raw.get("params")), returns=raw.get("returns", "void"),
                        output_param=raw.get("output_param"))
        if sig.returns not in TYPES:
            raise ValueError(f"Unsupported return type {sig.returns!r}")
        if sig.returns == "void" and not sig.output_param:
            raise ValueError("A void function needs output_param")
        return sig

    @property
    def is_class(self) -> bool:
        return self.cls is not None

    def uses(self, t: str) -> bool:
        types = [p.type for p in self.params] + [self.returns] + [p.type for p in self.constructor]
        for m in self.methods:
            types += [p.type for p in m.params] + [m.returns]
        return t in types


def _go_name(name: str) -> str:
    return name[:1].upper() + name[1:]


# ------------------------------------------------------------- starters ---


def starters(sig: Signature) -> dict[str, str]:
    return {"python": _py_starter(sig), "go": _go_starter(sig), "java": _java_starter(sig)}


PY_NODE_DOCS = {
    "ListNode": "# class ListNode:\n#     def __init__(self, val=0, next=None):\n#         self.val = val\n#         self.next = next\n",
    "TreeNode": "# class TreeNode:\n#     def __init__(self, val=0, left=None, right=None):\n#         self.val = val\n"
                "#         self.left = left\n#         self.right = right\n",
}
GO_NODE_DOCS = {
    "ListNode": "// type ListNode struct {\n//     Val  int\n//     Next *ListNode\n// }\n",
    "TreeNode": "// type TreeNode struct {\n//     Val   int\n//     Left  *TreeNode\n//     Right *TreeNode\n// }\n",
}
JAVA_NODE_DOCS = {
    "ListNode": "// class ListNode { int val; ListNode next; ListNode(int val) { this.val = val; } }\n",
    "TreeNode": "// class TreeNode { int val; TreeNode left, right; TreeNode(int val) { this.val = val; } }\n",
}


def _docs(sig: Signature, docs: dict[str, str]) -> str:
    out = "".join(d for t, d in docs.items() if sig.uses(t))
    return out + "\n" if out else ""


def _py_starter(sig: Signature) -> str:
    head = _docs(sig, PY_NODE_DOCS)
    if sig.is_class:
        ctor = ", ".join(["self"] + [f"{p.name}: {PY[p.type]}" for p in sig.constructor])
        lines = [f"class {sig.cls}:", "", f"    def __init__({ctor}):", "        pass", ""]
        for m in sig.methods:
            args = ", ".join(["self"] + [f"{p.name}: {PY[p.type]}" for p in m.params])
            lines += [f"    def {m.name}({args}) -> {PY[m.returns]}:", "        pass", ""]
        return head + "\n".join(lines).rstrip() + "\n"
    args = ", ".join(["self"] + [f"{p.name}: {PY[p.type]}" for p in sig.params])
    return head + f"class Solution:\n    def {sig.function}({args}) -> {PY[sig.returns]}:\n        pass\n"


def _go_starter(sig: Signature) -> str:
    head = _docs(sig, GO_NODE_DOCS)
    if sig.is_class:
        ctor = ", ".join(f"{p.name} {GO[p.type]}" for p in sig.constructor)
        lines = [f"type {sig.cls} struct {{", "}", "", f"func Constructor({ctor}) {sig.cls} {{",
                 f"\treturn {sig.cls}{{}}", "}", ""]
        for m in sig.methods:
            args = ", ".join(f"{p.name} {GO[p.type]}" for p in m.params)
            ret = f" {GO[m.returns]}" if m.returns != "void" else ""
            body = ["}"] if m.returns == "void" else [f"\treturn {_go_zero(m.returns)}", "}"]
            lines += [f"func (this *{sig.cls}) {_go_name(m.name)}({args}){ret} {{", *body, ""]
        return head + "\n".join(lines).rstrip() + "\n"
    args = ", ".join(f"{p.name} {GO[p.type]}" for p in sig.params)
    ret = f" {GO[sig.returns]}" if sig.returns != "void" else ""
    body = "" if sig.returns == "void" else f"\treturn {_go_zero(sig.returns)}\n"
    return head + f"func {sig.function}({args}){ret} {{\n{body}}}\n"


def _go_zero(t: str) -> str:
    if t in ("int", "long", "double", "char"):
        return "0"
    if t == "bool":
        return "false"
    if t == "string":
        return '""'
    return "nil"


def _java_starter(sig: Signature) -> str:
    head = _docs(sig, JAVA_NODE_DOCS)
    if sig.is_class:
        ctor = ", ".join(f"{JAVA[p.type]} {p.name}" for p in sig.constructor)
        lines = [f"class {sig.cls} {{", "", f"    public {sig.cls}({ctor}) {{", "    }", ""]
        for m in sig.methods:
            args = ", ".join(f"{JAVA[p.type]} {p.name}" for p in m.params)
            body = [] if m.returns == "void" else [f"        return {_java_zero(m.returns)};"]
            lines += [f"    public {JAVA[m.returns]} {m.name}({args}) {{", *body, "    }", ""]
        return head + "\n".join(lines).rstrip() + "\n}\n"
    args = ", ".join(f"{JAVA[p.type]} {p.name}" for p in sig.params)
    body = "" if sig.returns == "void" else f"        return {_java_zero(sig.returns)};\n"
    return head + (f"class Solution {{\n    public {JAVA[sig.returns]} {sig.function}({args}) {{\n"
                   f"{body}    }}\n}}\n")


def _java_zero(t: str) -> str:
    if t in ("int", "long", "double"):
        return "0"
    if t == "char":
        return "' '"
    if t == "bool":
        return "false"
    return "null"


# --------------------------------------------------------------- python ---

PY_PRELUDE = '''\
from typing import *
import collections, heapq, math, bisect, itertools, functools, string, re, random
from collections import *
from heapq import *
from functools import *
from itertools import *
from bisect import *
import bisect  # keep the module name usable (`from bisect import *` rebinds it to the function)
from math import inf


class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

'''

PY_HARNESS = '''

# ---------------------------------------------------------------- nexus harness
import json as _json, sys as _sys, time as _time, traceback as _tb


def _nx_list(xs):
    head = cur = ListNode()
    for x in xs or []:
        cur.next = ListNode(x)
        cur = cur.next
    return head.next


def _nx_tree(xs):
    if not xs or xs[0] is None:
        return None
    root = TreeNode(xs[0]); q = [root]; i = 1; k = 0
    while k < len(q) and i < len(xs):
        node = q[k]; k += 1
        if i < len(xs) and xs[i] is not None:
            node.left = TreeNode(xs[i]); q.append(node.left)
        i += 1
        if i < len(xs) and xs[i] is not None:
            node.right = TreeNode(xs[i]); q.append(node.right)
        i += 1
    return root


def _nx_out(v):
    if isinstance(v, ListNode):
        out = []; seen = 0
        while v is not None and seen < 100000:
            out.append(v.val); v = v.next; seen += 1
        return out
    if isinstance(v, TreeNode):
        out = []; q = [v]; k = 0
        while k < len(q):
            n = q[k]; k += 1
            if n is None:
                out.append(None)
            else:
                out.append(n.val); q.append(n.left); q.append(n.right)
        while out and out[-1] is None:
            out.pop()
        return out
    if isinstance(v, (list, tuple)):
        return [_nx_out(x) for x in v]
    return v


def _nx_in(v, t):
    if t == "ListNode":
        return _nx_list(v)
    if t == "TreeNode":
        return _nx_tree(v)
    return v


_NX_SIG = __SIG__


def _nx_case(case):
    sig = _NX_SIG
    if "class" in sig:
        ops, argss = case["ops"], case["args"]
        types = {m["name"]: m for m in sig["methods"]}
        ctor = [_nx_in(a, p["type"]) for a, p in zip(argss[0], sig["constructor"])]
        obj = globals()[sig["class"]](*ctor)
        out = [None]
        for op, a in zip(ops[1:], argss[1:]):
            m = types[op]
            r = getattr(obj, op)(*[_nx_in(x, p["type"]) for x, p in zip(a, m["params"])])
            out.append(_nx_out(r) if m["returns"] != "void" else None)
        return out
    args = [_nx_in(a, p["type"]) for a, p in zip(case["args"], sig["params"])]
    r = getattr(Solution(), sig["function"])(*args)
    if sig["returns"] == "void":
        names = [p["name"] for p in sig["params"]]
        return _nx_out(args[names.index(sig["output_param"])])
    return _nx_out(r)


def _nx_main():
    _sys.setrecursionlimit(100000)
    data = _json.loads(_sys.stdin.read())
    for i, case in enumerate(data["tests"]):
        t0 = _time.perf_counter()
        try:
            out = _nx_case(case)
            ms = (_time.perf_counter() - t0) * 1000
            line = {"i": i, "ok": True, "out": out, "ms": round(ms, 3)}
        except BaseException as e:  # noqa: BLE001 - report every failure per test
            tb = _tb.format_exception(type(e), e, e.__traceback__)
            line = {"i": i, "ok": False, "error": "".join(tb[-3:])[-1500:]}
        _sys.stdout.flush()
        print("\\n__MARK__" + _json.dumps(line), flush=True)


_nx_main()
'''


def python_program(sig: Signature, raw_sig: dict, code: str) -> str:
    harness = PY_HARNESS.replace("__SIG__", repr(_sig_dict(sig))).replace("__MARK__", MARK)
    return PY_PRELUDE + code + "\n" + harness


def _sig_dict(sig: Signature) -> dict:
    p = lambda ps: [{"name": x.name, "type": x.type} for x in ps]  # noqa: E731
    if sig.is_class:
        return {"class": sig.cls, "constructor": p(sig.constructor),
                "methods": [{"name": m.name, "params": p(m.params), "returns": m.returns} for m in sig.methods]}
    return {"function": sig.function, "params": p(sig.params), "returns": sig.returns,
            "output_param": sig.output_param}


# ------------------------------------------------------------------- go ---

GO_IMPORTS = ["encoding/json", "fmt", "io", "os", "time"]

GO_HARNESS = '''
// ---------------------------------------------------------------- nexus harness

type ListNode struct {
	Val  int
	Next *ListNode
}

type TreeNode struct {
	Val   int
	Left  *TreeNode
	Right *TreeNode
}

type nxCase struct {
	Args []json.RawMessage   `json:"args"`
	Ops  []string            `json:"ops"`
	CArgs [][]json.RawMessage `json:"-"`
}

func nxDec(raw json.RawMessage, v any) {
	if err := json.Unmarshal(raw, v); err != nil {
		panic(fmt.Sprintf("bad test input: %v", err))
	}
}

func decChar(raw json.RawMessage) byte {
	var s string
	nxDec(raw, &s)
	if len(s) == 0 {
		return 0
	}
	return s[0]
}

func decChars(raw json.RawMessage) []byte {
	var s []string
	nxDec(raw, &s)
	out := make([]byte, len(s))
	for i, x := range s {
		if len(x) > 0 {
			out[i] = x[0]
		}
	}
	return out
}

func decChars2(raw json.RawMessage) [][]byte {
	var s [][]string
	nxDec(raw, &s)
	out := make([][]byte, len(s))
	for i, row := range s {
		out[i] = make([]byte, len(row))
		for j, x := range row {
			if len(x) > 0 {
				out[i][j] = x[0]
			}
		}
	}
	return out
}

func decList(raw json.RawMessage) *ListNode {
	var xs []int
	nxDec(raw, &xs)
	head := &ListNode{}
	cur := head
	for _, x := range xs {
		cur.Next = &ListNode{Val: x}
		cur = cur.Next
	}
	return head.Next
}

func decTree(raw json.RawMessage) *TreeNode {
	var xs []*int
	nxDec(raw, &xs)
	if len(xs) == 0 || xs[0] == nil {
		return nil
	}
	root := &TreeNode{Val: *xs[0]}
	q := []*TreeNode{root}
	i := 1
	for k := 0; k < len(q) && i < len(xs); k++ {
		n := q[k]
		if i < len(xs) && xs[i] != nil {
			n.Left = &TreeNode{Val: *xs[i]}
			q = append(q, n.Left)
		}
		i++
		if i < len(xs) && xs[i] != nil {
			n.Right = &TreeNode{Val: *xs[i]}
			q = append(q, n.Right)
		}
		i++
	}
	return root
}

func encChar(b byte) any { return string([]byte{b}) }

func encChars(b []byte) any {
	out := make([]string, len(b))
	for i, x := range b {
		out[i] = string([]byte{x})
	}
	return out
}

func encChars2(b [][]byte) any {
	out := make([][]string, len(b))
	for i, row := range b {
		out[i] = encChars(row).([]string)
	}
	return out
}

func encList(n *ListNode) any {
	out := []int{}
	for seen := 0; n != nil && seen < 100000; seen++ {
		out = append(out, n.Val)
		n = n.Next
	}
	return out
}

func encTree(root *TreeNode) any {
	out := []any{}
	q := []*TreeNode{root}
	for k := 0; k < len(q); k++ {
		n := q[k]
		if n == nil {
			out = append(out, nil)
			continue
		}
		out = append(out, n.Val)
		q = append(q, n.Left, n.Right)
	}
	for len(out) > 0 && out[len(out)-1] == nil {
		out = out[:len(out)-1]
	}
	return out
}

func nxNorm(v any) any {
	// nil slices marshal as null; LeetCode treats them as empty.
	b, _ := json.Marshal(v)
	if string(b) == "null" {
		switch v.(type) {
		case []int, []int64, []float64, []bool, []string, [][]int, [][]string:
			return []any{}
		}
	}
	return v
}

func nxEmit(line map[string]any) {
	b, err := json.Marshal(line)
	if err != nil {
		b, _ = json.Marshal(map[string]any{"i": line["i"], "ok": false, "error": "could not encode the result: " + err.Error()})
	}
	os.Stdout.Sync()
	fmt.Printf("\\n__MARK__%s\\n", b)
}

func nxRun(i int, c map[string]json.RawMessage) {
	t0 := time.Now()
	defer func() {
		if r := recover(); r != nil {
			nxEmit(map[string]any{"i": i, "ok": false, "error": fmt.Sprint("panic: ", r)})
		}
	}()
	out := nxCall(c)
	ms := float64(time.Since(t0).Microseconds()) / 1000
	nxEmit(map[string]any{"i": i, "ok": true, "out": out, "ms": ms})
}

func main() {
	raw, _ := io.ReadAll(os.Stdin)
	var data struct {
		Tests []map[string]json.RawMessage `json:"tests"`
	}
	if err := json.Unmarshal(raw, &data); err != nil {
		fmt.Fprintln(os.Stderr, "bad input:", err)
		os.Exit(2)
	}
	for i, c := range data.Tests {
		nxRun(i, c)
	}
}
'''


def _go_dec(t: str, expr: str) -> str:
    if t in GO_SPECIAL_DEC:
        return f"{GO_SPECIAL_DEC[t]}({expr})"
    return f"func() {GO[t]} {{ var v {GO[t]}; nxDec({expr}, &v); return v }}()"


def _go_enc(t: str, expr: str) -> str:
    if t in GO_SPECIAL_ENC:
        return f"{GO_SPECIAL_ENC[t]}({expr})"
    return f"nxNorm({expr})"


def _go_call(sig: Signature) -> str:
    if sig.is_class:
        lines = ["func nxCall(c map[string]json.RawMessage) any {",
                 "\tvar ops []string", '\tnxDec(c["ops"], &ops)',
                 "\tvar args [][]json.RawMessage", '\tnxDec(c["args"], &args)']
        cargs = ", ".join(_go_dec(p.type, f"args[0][{k}]") for k, p in enumerate(sig.constructor))
        lines += [f"\tobj := Constructor({cargs})", "\tout := []any{nil}",
                  "\tfor k := 1; k < len(ops); k++ {", "\t\ta := args[k]", "\t\t_ = a", "\t\tswitch ops[k] {"]
        for m in sig.methods:
            margs = ", ".join(_go_dec(p.type, f"a[{k}]") for k, p in enumerate(m.params))
            call = f"obj.{_go_name(m.name)}({margs})"
            lines.append(f'\t\tcase "{m.name}":')
            if m.returns == "void":
                lines += [f"\t\t\t{call}", "\t\t\tout = append(out, nil)"]
            else:
                lines.append(f"\t\t\tout = append(out, {_go_enc(m.returns, call)})")
        lines += ["\t\tdefault:", '\t\t\tpanic("unknown operation " + ops[k])', "\t\t}", "\t}", "\treturn out", "}"]
        return "\n".join(lines)
    lines = ["func nxCall(c map[string]json.RawMessage) any {",
             "\tvar args []json.RawMessage", '\tnxDec(c["args"], &args)']
    for k, p in enumerate(sig.params):
        lines.append(f"\ta{k} := {_go_dec(p.type, f'args[{k}]')}")
    call = f"{sig.function}({', '.join(f'a{k}' for k in range(len(sig.params)))})"
    if sig.returns == "void":
        idx = [p.name for p in sig.params].index(sig.output_param)
        lines += [f"\t{call}", f"\treturn {_go_enc(sig.params[idx].type, f'a{idx}')}", "}"]
    else:
        lines += [f"\treturn {_go_enc(sig.returns, call)}", "}"]
    return "\n".join(lines)


_GO_IMPORT_BLOCK = re.compile(r"^\s*import\s*\((.*?)\)", re.S | re.M)
_GO_IMPORT_LINE = re.compile(r'^\s*import\s+((?:\w+\s+)?"[^"]+")\s*$', re.M)
_GO_PACKAGE = re.compile(r"^\s*package\s+\w+\s*$", re.M)


def _go_split(code: str) -> tuple[list[str], str]:
    """The user's imports (as spec lines) and their code without package/import clauses."""
    specs: list[str] = []
    for m in _GO_IMPORT_BLOCK.finditer(code):
        specs += [ln.strip() for ln in m.group(1).splitlines() if ln.strip() and not ln.strip().startswith("//")]
    code = _GO_IMPORT_BLOCK.sub("", code)
    specs += [m.group(1).strip() for m in _GO_IMPORT_LINE.finditer(code)]
    code = _GO_IMPORT_LINE.sub("", code)
    code = _GO_PACKAGE.sub("", code)
    return specs, code


def go_program(sig: Signature, code: str) -> str:
    user_imports, body = _go_split(code)
    specs = [f'"{p}"' for p in GO_IMPORTS]
    for s in user_imports:
        if s not in specs:
            specs.append(s)
    imports = "import (\n" + "\n".join(f"\t{s}" for s in specs) + "\n)\n"
    harness = GO_HARNESS.replace("__MARK__", MARK)
    return "package main\n\n" + imports + "\n" + body + "\n" + harness + "\n" + _go_call(sig) + "\n"


# ----------------------------------------------------------------- java ---

JAVA_HELPERS = r'''
class ListNode {
    int val; ListNode next;
    ListNode() {}
    ListNode(int val) { this.val = val; }
    ListNode(int val, ListNode next) { this.val = val; this.next = next; }
}

class TreeNode {
    int val; TreeNode left; TreeNode right;
    TreeNode() {}
    TreeNode(int val) { this.val = val; }
    TreeNode(int val, TreeNode left, TreeNode right) { this.val = val; this.left = left; this.right = right; }
}

/** A tiny JSON reader/writer and converters (no external libraries in the sandbox). */
final class J {
    private final String s; private int p;
    private J(String s) { this.s = s; }
    static Object parse(String s) { J j = new J(s); j.ws(); Object v = j.val(); return v; }
    private void ws() { while (p < s.length() && Character.isWhitespace(s.charAt(p))) p++; }
    private Object val() {
        ws(); char c = s.charAt(p);
        if (c == '{') { p++; Map<String, Object> m = new LinkedHashMap<>(); ws();
            if (s.charAt(p) == '}') { p++; return m; }
            while (true) { ws(); String k = str(); ws(); p++; m.put(k, val()); ws(); char d = s.charAt(p++); if (d == '}') return m; } }
        if (c == '[') { p++; List<Object> a = new ArrayList<>(); ws();
            if (s.charAt(p) == ']') { p++; return a; }
            while (true) { a.add(val()); ws(); char d = s.charAt(p++); if (d == ']') return a; } }
        if (c == '"') return str();
        if (s.startsWith("true", p)) { p += 4; return Boolean.TRUE; }
        if (s.startsWith("false", p)) { p += 5; return Boolean.FALSE; }
        if (s.startsWith("null", p)) { p += 4; return null; }
        int st = p; while (p < s.length() && "+-0123456789.eE".indexOf(s.charAt(p)) >= 0) p++;
        String num = s.substring(st, p);
        if (num.contains(".") || num.contains("e") || num.contains("E")) return Double.parseDouble(num);
        return Long.parseLong(num);
    }
    private String str() {
        StringBuilder b = new StringBuilder(); p++;
        while (true) { char c = s.charAt(p++);
            if (c == '"') return b.toString();
            if (c == '\\') { char e = s.charAt(p++);
                switch (e) { case 'n': b.append('\n'); break; case 't': b.append('\t'); break; case 'r': b.append('\r'); break;
                    case 'b': b.append('\b'); break; case 'f': b.append('\f'); break;
                    case 'u': b.append((char) Integer.parseInt(s.substring(p, p + 4), 16)); p += 4; break;
                    default: b.append(e); } }
            else b.append(c); }
    }

    @SuppressWarnings("unchecked") static List<Object> L(Object o) { return (List<Object>) o; }
    static int i(Object o) { return ((Number) o).intValue(); }
    static long l(Object o) { return ((Number) o).longValue(); }
    static double d(Object o) { return ((Number) o).doubleValue(); }
    static boolean b(Object o) { return (Boolean) o; }
    static String s(Object o) { return (String) o; }
    static char c(Object o) { String x = (String) o; return x.isEmpty() ? 0 : x.charAt(0); }
    static int[] ia(Object o) { List<Object> a = L(o); int[] r = new int[a.size()]; for (int k = 0; k < r.length; k++) r[k] = i(a.get(k)); return r; }
    static long[] la(Object o) { List<Object> a = L(o); long[] r = new long[a.size()]; for (int k = 0; k < r.length; k++) r[k] = l(a.get(k)); return r; }
    static double[] da(Object o) { List<Object> a = L(o); double[] r = new double[a.size()]; for (int k = 0; k < r.length; k++) r[k] = d(a.get(k)); return r; }
    static boolean[] ba(Object o) { List<Object> a = L(o); boolean[] r = new boolean[a.size()]; for (int k = 0; k < r.length; k++) r[k] = b(a.get(k)); return r; }
    static String[] sa(Object o) { List<Object> a = L(o); String[] r = new String[a.size()]; for (int k = 0; k < r.length; k++) r[k] = s(a.get(k)); return r; }
    static char[] ca(Object o) { List<Object> a = L(o); char[] r = new char[a.size()]; for (int k = 0; k < r.length; k++) r[k] = c(a.get(k)); return r; }
    static int[][] ia2(Object o) { List<Object> a = L(o); int[][] r = new int[a.size()][]; for (int k = 0; k < r.length; k++) r[k] = ia(a.get(k)); return r; }
    static String[][] sa2(Object o) { List<Object> a = L(o); String[][] r = new String[a.size()][]; for (int k = 0; k < r.length; k++) r[k] = sa(a.get(k)); return r; }
    static char[][] ca2(Object o) { List<Object> a = L(o); char[][] r = new char[a.size()][]; for (int k = 0; k < r.length; k++) r[k] = ca(a.get(k)); return r; }
    static List<Integer> il(Object o) { List<Integer> r = new ArrayList<>(); for (Object x : L(o)) r.add(i(x)); return r; }
    static List<String> sl(Object o) { List<String> r = new ArrayList<>(); for (Object x : L(o)) r.add(s(x)); return r; }
    static List<List<Integer>> il2(Object o) { List<List<Integer>> r = new ArrayList<>(); for (Object x : L(o)) r.add(il(x)); return r; }
    static List<List<String>> sl2(Object o) { List<List<String>> r = new ArrayList<>(); for (Object x : L(o)) r.add(sl(x)); return r; }
    static ListNode ln(Object o) { ListNode h = new ListNode(), cur = h; for (Object x : L(o)) { cur.next = new ListNode(i(x)); cur = cur.next; } return h.next; }
    static TreeNode tn(Object o) {
        List<Object> xs = L(o); if (xs.isEmpty() || xs.get(0) == null) return null;
        TreeNode root = new TreeNode(i(xs.get(0))); List<TreeNode> q = new ArrayList<>(); q.add(root); int k = 0, n = 1;
        while (k < q.size() && n < xs.size()) { TreeNode cur = q.get(k++);
            if (n < xs.size() && xs.get(n) != null) { cur.left = new TreeNode(i(xs.get(n))); q.add(cur.left); } n++;
            if (n < xs.size() && xs.get(n) != null) { cur.right = new TreeNode(i(xs.get(n))); q.add(cur.right); } n++; }
        return root;
    }

    static String w(Object v) { StringBuilder b = new StringBuilder(); w(b, v); return b.toString(); }
    static void w(StringBuilder b, Object v) {
        if (v == null) { b.append("null"); return; }
        if (v instanceof Boolean || v instanceof Integer || v instanceof Long || v instanceof Short) { b.append(v); return; }
        if (v instanceof Double || v instanceof Float) { double x = ((Number) v).doubleValue();
            if (Double.isNaN(x) || Double.isInfinite(x)) b.append("null"); else b.append(x); return; }
        if (v instanceof Character) { ws(b, String.valueOf(v)); return; }
        if (v instanceof String) { ws(b, (String) v); return; }
        if (v instanceof int[]) { int[] a = (int[]) v; b.append('['); for (int k = 0; k < a.length; k++) { if (k > 0) b.append(','); b.append(a[k]); } b.append(']'); return; }
        if (v instanceof long[]) { long[] a = (long[]) v; b.append('['); for (int k = 0; k < a.length; k++) { if (k > 0) b.append(','); b.append(a[k]); } b.append(']'); return; }
        if (v instanceof double[]) { double[] a = (double[]) v; b.append('['); for (int k = 0; k < a.length; k++) { if (k > 0) b.append(','); w(b, a[k]); } b.append(']'); return; }
        if (v instanceof boolean[]) { boolean[] a = (boolean[]) v; b.append('['); for (int k = 0; k < a.length; k++) { if (k > 0) b.append(','); b.append(a[k]); } b.append(']'); return; }
        if (v instanceof char[]) { char[] a = (char[]) v; b.append('['); for (int k = 0; k < a.length; k++) { if (k > 0) b.append(','); ws(b, String.valueOf(a[k])); } b.append(']'); return; }
        if (v instanceof Object[]) { Object[] a = (Object[]) v; b.append('['); for (int k = 0; k < a.length; k++) { if (k > 0) b.append(','); w(b, a[k]); } b.append(']'); return; }
        if (v instanceof Collection) { b.append('['); int k = 0; for (Object x : (Collection<?>) v) { if (k++ > 0) b.append(','); w(b, x); } b.append(']'); return; }
        if (v instanceof ListNode) { b.append('['); ListNode n = (ListNode) v; int k = 0;
            while (n != null && k < 100000) { if (k++ > 0) b.append(','); b.append(n.val); n = n.next; } b.append(']'); return; }
        if (v instanceof TreeNode) { List<Object> out = new ArrayList<>(); List<TreeNode> q = new ArrayList<>(); q.add((TreeNode) v);
            for (int k = 0; k < q.size(); k++) { TreeNode n = q.get(k); if (n == null) { out.add(null); continue; } out.add(n.val); q.add(n.left); q.add(n.right); }
            while (!out.isEmpty() && out.get(out.size() - 1) == null) out.remove(out.size() - 1);
            w(b, out); return; }
        if (v instanceof Map) { b.append('{'); int k = 0; for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {
            if (k++ > 0) b.append(','); ws(b, String.valueOf(e.getKey())); b.append(':'); w(b, e.getValue()); } b.append('}'); return; }
        ws(b, String.valueOf(v));
    }
    static void ws(StringBuilder b, String x) {
        b.append('"');
        for (int k = 0; k < x.length(); k++) { char c = x.charAt(k);
            switch (c) { case '"': b.append("\\\""); break; case '\\': b.append("\\\\"); break; case '\n': b.append("\\n"); break;
                case '\r': b.append("\\r"); break; case '\t': b.append("\\t"); break;
                default: if (c < 0x20) b.append(String.format("\\u%04x", (int) c)); else b.append(c); } }
        b.append('"');
    }
}
'''

JAVA_MAIN = r'''
public class Main {
    static Object call(Map<String, Object> c) throws Exception {
__CALL__
    }

    public static void main(String[] argv) throws Exception {
        String in = new String(System.in.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8);
        @SuppressWarnings("unchecked") Map<String, Object> data = (Map<String, Object>) J.parse(in);
        List<Object> tests = J.L(data.get("tests"));
        for (int i = 0; i < tests.size(); i++) {
            @SuppressWarnings("unchecked") Map<String, Object> c = (Map<String, Object>) tests.get(i);
            String line;
            long t0 = System.nanoTime();
            try {
                Object out = call(c);
                double ms = (System.nanoTime() - t0) / 1e6;
                line = "{\"i\":" + i + ",\"ok\":true,\"out\":" + J.w(out) + ",\"ms\":" + ms + "}";
            } catch (Throwable e) {
                java.io.StringWriter sw = new java.io.StringWriter();
                e.printStackTrace(new java.io.PrintWriter(sw));
                String tr = sw.toString(); if (tr.length() > 1500) tr = tr.substring(0, 1500);
                line = "{\"i\":" + i + ",\"ok\":false,\"error\":" + J.w(tr) + "}";
            }
            System.out.flush();
            System.out.println("\n__MARK__" + line);
            System.out.flush();
        }
    }
}
'''


def _java_dec(t: str, expr: str) -> str:
    return f"{JAVA_DEC[t]}({expr})"


def _java_call(sig: Signature) -> str:
    ind = " " * 8
    if sig.is_class:
        lines = ['List<Object> ops = J.L(c.get("ops"));', 'List<Object> args = J.L(c.get("args"));',
                 "List<Object> a0 = J.L(args.get(0));",
                 f"{sig.cls} obj = new {sig.cls}("
                 + ", ".join(_java_dec(p.type, f"a0.get({k})") for k, p in enumerate(sig.constructor)) + ");",
                 "List<Object> out = new ArrayList<>(); out.add(null);",
                 "for (int k = 1; k < ops.size(); k++) {",
                 "    List<Object> a = J.L(args.get(k));",
                 "    switch ((String) ops.get(k)) {"]
        for m in sig.methods:
            margs = ", ".join(_java_dec(p.type, f"a.get({k})") for k, p in enumerate(m.params))
            call = f"obj.{m.name}({margs})"
            if m.returns == "void":
                lines.append(f'        case "{m.name}": {call}; out.add(null); break;')
            else:
                lines.append(f'        case "{m.name}": out.add({call}); break;')
        lines += ['        default: throw new RuntimeException("unknown operation " + ops.get(k));', "    }", "}",
                  "return out;"]
        return "\n".join(ind + ln for ln in lines)
    lines = ['List<Object> args = J.L(c.get("args"));']
    for k, p in enumerate(sig.params):
        lines.append(f"{JAVA[p.type]} a{k} = {_java_dec(p.type, f'args.get({k})')};")
    call = f"new Solution().{sig.function}({', '.join(f'a{k}' for k in range(len(sig.params)))})"
    if sig.returns == "void":
        idx = [p.name for p in sig.params].index(sig.output_param)
        lines += [f"{call};", f"return a{idx};"]
    else:
        lines.append(f"return {call};")
    return "\n".join(ind + ln for ln in lines)


_JAVA_IMPORT = re.compile(r"^\s*import\s+[\w.]+(?:\.\*)?\s*;\s*$", re.M)
_JAVA_PACKAGE = re.compile(r"^\s*package\s+[\w.]+\s*;\s*$", re.M)


def java_program(sig: Signature, code: str) -> str:
    imports = ["import java.util.*;", "import java.util.function.*;", "import java.util.stream.*;"]
    for m in _JAVA_IMPORT.finditer(code):
        line = m.group(0).strip()
        if line not in imports:
            imports.append(line)
    body = _JAVA_PACKAGE.sub("", _JAVA_IMPORT.sub("", code))
    main = JAVA_MAIN.replace("__CALL__", _java_call(sig)).replace("__MARK__", MARK)
    # Source-file mode runs the first top-level class, so Main must come first.
    return "\n".join(imports) + "\n" + main + "\n" + body + "\n" + JAVA_HELPERS


# --------------------------------------------------------------- verdict ---


def build_program(language: str, sig: Signature, code: str) -> str:
    if language == "python":
        return python_program(sig, {}, code)
    if language == "go":
        return go_program(sig, code)
    if language == "java":
        return java_program(sig, code)
    raise ValueError(f"No judge for {language}")


def _round(v: Any) -> Any:
    if isinstance(v, float):
        return v
    if isinstance(v, list):
        return [_round(x) for x in v]
    return v


def _floats_close(a: Any, b: Any, tol: float = 1e-5) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=tol, abs_tol=tol)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_floats_close(x, y, tol) for x, y in zip(a, b))
    return a == b


def _key(v: Any) -> str:
    return json.dumps(v, sort_keys=True)


def matches(got: Any, expected: Any, mode: str = "exact") -> bool:
    if (got is None and expected == []) or (got == [] and expected is None):  # empty list/tree as null/nil
        return True
    if mode == "exact":
        return got == expected or _floats_close(got, expected)
    if mode == "float":
        return _floats_close(got, expected)
    if mode == "unordered":
        return isinstance(got, list) and isinstance(expected, list) and \
            sorted(map(_key, got)) == sorted(map(_key, expected))
    if mode == "unordered_nested":
        def norm(xs):
            return sorted(_key(sorted(map(_key, x)) if isinstance(x, list) else x) for x in xs)
        return isinstance(got, list) and isinstance(expected, list) and norm(got) == norm(expected)
    if mode == "any_of":
        return any(matches(got, e, "exact") for e in expected)
    raise ValueError(f"Unknown compare mode {mode!r}")


COMPILE_HINTS = {
    "python": ("SyntaxError", "IndentationError", "TabError"),
    "go": ("# command-line-arguments",),
    "java": ("error: compilation failed", ": error:"),
}


@dataclass
class TestOutcome:
    index: int
    passed: bool
    hidden: bool
    ms: float | None = None
    got: Any = None
    expected: Any = None
    input: Any = None
    error: str | None = None

    def public(self) -> dict:
        d = {"index": self.index, "passed": self.passed, "hidden": self.hidden, "ms": self.ms}
        if not self.hidden:
            d.update(got=self.got, expected=self.expected, input=self.input, error=self.error)
        elif self.error:
            d["error"] = "Runtime error on a hidden test."
        return d


@dataclass
class Judgement:
    verdict: str
    passed: int
    total: int
    ms: int | None
    tests: list[TestOutcome]
    stdout: str = ""
    stderr: str = ""
    message: str = ""

    def public(self) -> dict:
        return {"verdict": self.verdict, "passed": self.passed, "total": self.total, "ms": self.ms,
                "tests": [t.public() for t in self.tests], "stdout": self.stdout[-8000:],
                "stderr": self.stderr[-8000:], "message": self.message}


def parse_output(stdout: str) -> tuple[dict[int, dict], str]:
    """Marker lines → results by test index; everything else is the learner's own output."""
    results: dict[int, dict] = {}
    rest: list[str] = []
    for line in stdout.splitlines():
        if line.startswith(MARK):
            try:
                d = json.loads(line[len(MARK):])
                results[int(d["i"])] = d
            except (ValueError, KeyError):
                rest.append(line)
        else:
            rest.append(line)
    return results, "\n".join(rest).strip("\n")


def judge_result(language: str, run: RunResult, tests: list[dict], hidden_from: int, compare: str) -> Judgement:
    if run.error:
        return Judgement("internal_error", 0, len(tests), None, [], run.stdout, run.stderr, run.error)
    results, own = parse_output(run.stdout)
    outcomes: list[TestOutcome] = []
    for i, t in enumerate(tests):
        hidden = i >= hidden_from
        r = results.get(i)
        expected = t.get("expected")  # absent when the answer is an empty list/tree (null)
        inp = {"ops": t["ops"], "args": t["args"]} if "ops" in t else t.get("args")
        if r is None:
            outcomes.append(TestOutcome(i, False, hidden, input=inp, expected=expected))
        elif not r.get("ok"):
            outcomes.append(TestOutcome(i, False, hidden, input=inp, expected=expected, error=r.get("error")))
        else:
            ok = matches(r.get("out"), expected, compare)
            outcomes.append(TestOutcome(i, ok, hidden, r.get("ms"), r.get("out"), expected, inp))
    passed = sum(o.passed for o in outcomes)
    total_ms = sum(o.ms or 0 for o in outcomes)
    ms = int(round(total_ms)) if results else None

    if not results and run.exit_code not in (0, None) and any(h in run.stderr for h in COMPILE_HINTS[language]):
        verdict, msg = "compile_error", "The code did not compile."
    elif run.timed_out:
        verdict, msg = "time_limit", f"Time limit exceeded after {len(results)} of {len(tests)} tests."
    elif any(o.error for o in outcomes):
        verdict, msg = "runtime_error", "A test raised an error."
    elif len(results) < len(tests):
        if run.exit_code == 137 or "out of memory" in run.stderr:
            verdict, msg = "runtime_error", "Memory limit exceeded."
        else:
            verdict, msg = "runtime_error", "The program exited before finishing every test."
    elif passed == len(tests):
        verdict, msg = "accepted", f"All {len(tests)} tests passed."
    else:
        verdict, msg = "wrong_answer", f"{passed} of {len(tests)} tests passed."
    return Judgement(verdict, passed, len(tests), ms, outcomes, own, run.stderr, msg)


async def judge(runner: Runner, language: str, signature: dict, code: str, tests: list[dict],
                hidden_from: int | None = None, compare: str = "exact",
                timeout_s: float | None = None, support: str = "") -> Judgement:
    """`support` is extra source appended after the learner's code: the driver of a threaded exercise,
    which the signature then describes and which calls into what the learner wrote."""
    sig = Signature.parse(signature)
    program = build_program(language, sig, code + ("\n\n" + support if support else ""))
    payload = json.dumps({"tests": [{k: v for k, v in t.items() if k != "expected"} for t in tests]})
    run = await runner.run(language, program, payload, timeout_s=timeout_s)
    res = judge_result(language, run, tests, len(tests) if hidden_from is None else hidden_from, compare)
    off = _line_offset(program, code)
    if off:
        n = code.count("\n") + 1
        if res.stderr:
            res.stderr = remap_lines(res.stderr, off, n)
        for t in res.tests:
            if t.error:
                t.error = remap_lines(t.error, off, n)
    return res


_SKIP_LINE = re.compile(r"^\s*(import\b|package\b|\)|\(|\s*\"[\w./-]+\"\s*$|$)")
_ERR_LINE = re.compile(r'(main\.py", line |main\.go:|Main\.java:)(\d+)')


def _line_offset(program: str, code: str) -> int:
    """How many lines the harness adds before the user's code, found by locating the first real user line."""
    prog = program.split("\n")
    for k, line in enumerate(code.split("\n")):
        if _SKIP_LINE.match(line):
            continue
        try:
            return prog.index(line) - k
        except ValueError:
            return 0
    return 0


def remap_lines(stderr: str, offset: int, user_lines: int) -> str:
    """Rewrite file:line references so they point into the user's code instead of the generated program."""
    def sub(m: re.Match) -> str:
        n = int(m.group(2)) - offset
        return f"{m.group(1)}{n}" if 1 <= n <= user_lines else m.group(0)
    return _ERR_LINE.sub(sub, stderr)
