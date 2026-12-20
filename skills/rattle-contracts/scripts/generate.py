#!/usr/bin/env python3
"""Generate one small Rattle library from an explicit, testable validation rule."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

PIN = "3237c1496bb7566637d2bacf51c67d8c984d4e56"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique_keys(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
    return dict(pairs)


def checked_examples(s, literal, accepts):
    tests = []
    for flag, key in [(True, "accept"), (False, "reject")]:
        cases = s[key]
        require(isinstance(cases, list) and 1 <= len(cases) <= 16, f"Provide 1..16 {key} cases")
        for i, case in enumerate(cases):
            code = literal(case)
            require(accepts(case) == flag, f"Review {key}[{i}]. It contradicts the rule.")
            tests.append(f"    assert!(CheckedValue::new({code}).is_{'some' if flag else 'none'}());")
    return "\n".join(tests)


def interval(s):
    lo, hi = s["min"], s["max"]
    require(type(lo) is int and type(hi) is int and 0 <= lo <= hi <= 4294967295,
            "Use inclusive unsigned 32-bit bounds in ascending order")

    def literal(x):
        require(type(x) is int and 0 <= x <= 4294967295, "Examples must fit u32")
        return str(x)

    tests = checked_examples(s, literal, lambda x: lo <= x <= hi)
    return "u32", "ℕ", f"leb {lo} v && leb v {hi}", f"{lo} <= v && v <= {hi}", tests


def mod11(s):
    w = s["weights"]
    require(isinstance(w, list) and 2 <= len(w) <= 16 and
            all(type(a) is int and 1 <= a <= 99 for a in w), "Use 2..16 weights from 1 to 99")
    reject = s["reject_repeated"]
    require(type(reject) is bool, "Set reject_repeated to true or false")
    n = len(w)

    def literal(x):
        require(isinstance(x, str) and len(x) == n+1 and x.isascii() and x.isdigit(),
                f"Examples must contain exactly {n+1} ASCII digits, including the check digit")
        return "[" + ", ".join(x) + "]"

    def accepts(x):
        total = sum(a * int(c) for a, c in zip(w, x))
        return (not reject or len(set(x)) > 1) and int(x[-1]) == (10 * total % 11) % 10

    tests = checked_examples(s, literal, accepts)
    decl = [f"eqb (length v) {n+1}"] + [f"ltb (at v {i}) 10" for i in range(n+1)]
    impl = [f"(v[{i}] <= 9)" for i in range(n+1)]
    if reject:
        same = " && ".join(f"eqb (at v 0) (at v {i})" for i in range(1, n+1))
        decl.append(f"not ({same})")
        impl.append("(" + " | ".join(f"(v[{i}] != v[0])" for i in range(1, n+1)) + ")")
    total = " + ".join(f"{a} * at v {i}" for i, a in enumerate(w))
    decl.append(f"eqb (check_digit ({total})) (at v {n})")
    # The specification uses a direct dot product. The implementation works
    # from right to left. Even 16 * 99 * 255 fits in u32.
    dot = " + ".join(f"(v[{i}] as u32) * {w[i]}" for i in reversed(range(n)))
    body = (f"{{\n            let rem = ({dot}) % 11;\n"
            "            let digit = if rem <= 1 { 0 } else { 11 - rem };\n            "
            + " &\n            ".join(impl + [f"(digit == v[{n}] as u32)"]) + "\n        }")
    return f"[u8; {n+1}]", "List ℕ", " &&\n    ".join(decl), body, tests


def generate(s):
    require(isinstance(s, dict), "Expected a JSON object")
    name = s.get("name")
    require(isinstance(name, str) and re.fullmatch("[a-z][a-z0-9_]{0,39}", name), "Use a short snake_case name")
    kind = s.get("kind")
    require(kind in ("range", "mod11"), "Supported kinds: range, mod11")
    fields = {"min", "max"} if kind == "range" else {"weights", "reject_repeated"}
    expected = {"kind", "name", "accept", "reject"} | fields
    require(set(s) == expected, f"Expected exactly {sorted(expected)}")
    rt, model, decision, expr, tests = (interval if kind == "range" else mod11)(s)
    crate = "rule_" + name
    build = f'''load("//bazel:rules.bzl", "rattle_library", "rattle_test")

rattle_library(
    name = "{crate}",
    visibility = ["//visibility:public"],
    deps = ["//library/std"],
)

rattle_test(name = "examples", crate = ":{crate}", size = "small")
'''
    spec = """from Prim.Native.Nat use ℕ, ◌+◌, ◌-◌, ◌*◌, ◌%◌
from native.Bool use eqb, ltb, leb
from native.List use get_or, length
from std.Bool use Bool, cond, not, ◌&&◌
from std.List use List
from std.Option use Option, some, none

"""
    if kind == "mod11":
        spec += """abbrev pub at : List ℕ → ℕ → ℕ
at v i = get_or v i 0

abbrev pub check_digit : ℕ → ℕ
check_digit s = cond (ltb (s % 11) 2) 0 (11 - (s % 11))

"""
    spec += f"""abbrev pub valid : {model} → Bool
valid v =
    {decision}

abbrev pub accept : {model} → Option ({model})
accept v = cond (valid v) (some v) none
"""
    code = f"""//! {name} accepts a normalized value. Text conversion is outside this contract.
#![total]
use std::marker::Model;

#[derive(Drop)]
pub struct CheckedValue {{
    value: {rt},
    ghost valid: {{ specs.valid value ≡ true }},
}}

impl Model for CheckedValue {{
    ghost Value = {{ {model} }};
    ghost CheckedValue = {{ λ value. value }};
}}

impl CheckedValue {{
    pub fn new(v: {rt}) -> Option<CheckedValue>
        ensures decision {{ result ≡ specs.accept v }}
    {{
        let ok = {expr};
        if !ok {{
            return None;
        }}
        Some(CheckedValue {{ value: v }})
    }}

    pub fn value(&self) -> &{rt}
        ensures same {{ result.now ≡ self.now }}
        ensures valid {{ specs.valid result.now ≡ true }}
    {{
        &self.value
    }}
}}

#[test]
fn agreed_examples() {{
{tests}
}}
"""
    return {"BUILD.bazel": build, "specs/Lib.antt": spec, "src/lib.rt": code,
            "proofs/Lib.antt": "pub from Rattle.core.specs.Lemmas.Auto use with_elements as default_tactic\n"}


def verify(folder, name):
    workspace = Path(os.environ["RATTLE_WORKSPACE"]).resolve()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=workspace, text=True).strip()
    require(rev == PIN and (workspace / "build/rattle").is_file(), f"Use Rattle {PIN} with build/rattle")
    checked = os.environ.get("RATTLE_CHECKED", "off")
    require(checked in ("off", "take"), "Choose checked=off or checked=take")
    with tempfile.TemporaryDirectory(dir=workspace, prefix="br_rule_") as path:
        work = Path(path)
        shutil.copytree(folder, work / "lib")
        target = f"//{work.name}/lib:"
        opts = ["--jobs=1", "--define", f"checked={checked}"]
        bazel = os.environ.get("BAZEL", "bazel")
        for action, label in [("build", "rule_" + name), ("test", "examples")]:
            subprocess.run([bazel, action, *opts, target + label], cwd=workspace, check=True)
        src = work / "lib/src/lib.rt"
        src.write_text(src.read_text().replace("if !ok {", "if ok {", 1))
        result = subprocess.run([bazel, "build", *opts, target + "rule_" + name], cwd=workspace,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if not result.returncode or not re.search(r"goal returns[^,]*clause-decision", result.stdout):
            print(result.stdout[-3000:], file=sys.stderr)
            raise ValueError("Inversion did not yield the expected decision proof failure")
    print(f"Verified {name}. Examples passed and the inverted decision failed its proof.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rule", type=Path)
    parser.add_argument("--out", required=True, type=Path, help="New directory for the generated crate")
    parser.add_argument("--verify", action="store_true", help="Build, run examples and try the inverted decision")
    args = parser.parse_args()
    try:
        rule = json.loads(args.rule.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        files = generate(rule)
        args.out.mkdir(parents=True, exist_ok=False)
        for key, body in files.items():
            path = args.out / key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        print(f"Generated {args.out}. Proof status pending.", flush=True)
        if args.verify:
            verify(args.out, rule["name"])
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
