"""The model-alone benchmark of docs/benchmark.md: what a language model draws from one call, with no tools.

    scripts/model_bench.py run OUT                 one call per route, model and repeat; render and check each
    scripts/model_bench.py repair RUN OUT          each spec of a finished run back to its model once, with feedback
    scripts/model_bench.py shuffle OUT DIR...      the PNGs under the DIRs, unlabelled and in random order, for a judge

A dev tool, not part of the renderer. It needs the `claude` command (Claude Code), signed in, and `rsvg-convert`;
every call is made on that account and is billed to it. The strip, the spec route's reference card and the judges'
checklist are in scripts/model_bench/.

OUT must be outside this repository: a spec inside it would find the project's cast files, which the prompt says
aren't there, and the calls would start below the project's own instructions.

The `script` route runs the program a model wrote, with this user's rights, with network access and with no
sandbox; it gets a bare environment (PATH, HOME, LANG), not this shell's. Run this benchmark only where that is
acceptable.

Results append to OUT/results.jsonl, one JSON object a call. Started again, a run skips every call that has a
record, except one whose call itself failed (`call_failed`, `call_error`), which is made, and billed, again. The
48 calls of `run` took about 55 minutes, four at a time, and the 43 of `repair` about 10; Claude Code put them at
about US$29 and US$16.
"""
import os
import argparse
import base64
import concurrent.futures
import html
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(__file__).resolve().parent / "model_bench"
COMICSPEC = str(ROOT / ".venv" / "bin" / "comicspec")

MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5", "fable": "claude-fable-5-2"}
ROUTES = ("spec-short", "spec-full", "svg", "script")
SYSTEM = "You are drawing a comic strip as a file. Reply with exactly one fenced code block holding the complete file, and nothing outside it."

# the brief's lines, as a render's <text> must carry them (emphasis and line breaks aside)
LINES = (
    "A GLEEOK HAS THREE EYES. KEESE AND HINOXES AND FROXES HAVE ONE EYE.",
    "GUESS WHICH MONSTER HAS THE MOST EYES? DO YOU KNOW WHICH ONE, DADDY?",
    "GANONDORF.", "WHICH STAGE?", "STAGE THREE.", "ALMOST. STAGE FOUR.", "WHAT'S THE DIFFERENCE?",
    "STAGE FOUR HAS UNCOUNTABLE EYES.", "...THEY'RE ALL LOOKING AT ME. EVEN YOUR NEW ONE.",
)

CAST = """## The two characters' looks, to write into `cast:` (there are no cast files to pull from: do not use `from:`)

kai: {hairstyle: spiky, hair: "#5A3A22", iris: "#4A3A2A", top: "#3E7D3A", bottom: "#6B4F35", s: 0.72, ground: 425}
tom: {shape: masculine, hairstyle: quiff, hair: "#E9C46A", top: "#3D4A5C", bottom: "#3A3A44", iris: "#4A3A2A", ground: 425}
"""

PLAIN = ("The SVG is plain: no <foreignObject>, no scripts, nothing fetched from a URL, no embedded raster images. "
         "Use the font stack 'Chalkboard SE','Comic Sans MS',cursive for the lettering.")
TASKS = {
    "spec": "# Task\n\nWrite a comicspec YAML spec for the strip in the brief below, using only what the reference above "
            "describes. Reply with one ```yaml block holding the whole spec.\n\n",
    "svg": "# Task\n\nDraw the strip in the brief below as one complete SVG file, every element written out. " + PLAIN +
           " Reply with one ```svg block holding the whole file.\n\n",
    "script": "# Task\n\nWrite a standalone Python 3 program, standard library only, that draws the strip in the brief "
              "below: run as `python3 prog.py OUT.svg` it writes the strip to OUT.svg. " + PLAIN +
              " Seed any randomness. Reply with one ```python block holding the whole program.\n\n",
}
REPAIR = ("\n\n# Your first spec\n\n```yaml\n{spec}```\n\n# What the renderer said\n\n{said}\n\n# Task now\n\n"
          "Correct the spec so that it renders and draws the brief well. {look}"
          "Reply with one ```yaml block holding the whole corrected spec.")
LOOK = ("The picture above is the render: look at it for covered faces, things out of place and anything the brief "
        "asks for that is missing. ")

Record = dict[str, Any]


# ---- the prompt, and what comes back ---------------------------------------------------------------------------

def prompt(route: str) -> str:
    """The one message a route's call sends: its reference material, if any, the task and the brief."""
    brief = (DATA / "brief.md").read_text()
    if route == "spec-short":
        return (DATA / "card.md").read_text() + "\n" + CAST + "\n" + TASKS["spec"] + brief
    if route == "spec-full":
        docs = (ROOT / "docs" / "spec-format.md").read_text() + "\n\n" + (ROOT / "docs" / "lettering.md").read_text()
        return "# comicspec's documentation\n\n" + docs + "\n" + CAST + "\n" + TASKS["spec"] + brief
    if route in TASKS:
        return TASKS[route] + brief
    raise ValueError(f"route must be one of {', '.join(ROUTES)}, not {route!r}")


def block(reply: str) -> str | None:
    """The body of the last fenced code block in a reply, or None when it has none."""
    found = re.findall(r"```[a-zA-Z0-9_+-]*[ \t]*\n(.*?)```", reply, re.S)
    return found[-1] if found else None


def _squash(text: str) -> str:
    text = html.unescape(text).replace("’", "'").replace("‘", "'").replace("…", "...").upper()
    return re.sub(r"\s+", "", text)


def lines_present(svg: str) -> int:
    """How many of the brief's nine lines an SVG's <text> elements carry, whatever their line breaks."""
    body = _squash(re.sub(r"<[^>]+>", "", " ".join(re.findall(r"<text\b.*?</text>", svg, re.S))))
    return sum(_squash(line) in body for line in LINES)


def is_plain(svg: str) -> bool:
    """Whether an SVG keeps the output invariant: no <foreignObject>, script or raster, nothing fetched."""
    return not re.search(r"<foreignObject|<script|<image|href=[\"']https?:", svg)


def renderer_said(code: int, output: str, spec: str) -> str:
    """What `comicspec render` said about a spec, as the repair call is told it: the error without its traceback,
    or the lint's warnings, with the spec's path shortened to `spec.yaml`."""
    lines = [ln.replace(spec, "spec.yaml") for ln in output.splitlines() if ln.strip() and not ln.startswith("in /")]
    lines = [ln for ln in lines if ln.strip() != "in spec.yaml"]
    start = max((i for i, ln in enumerate(lines) if ln.startswith("Traceback")), default=None)
    if start is not None:
        rest = lines[start + 1:]
        lines = rest[next((i for i, ln in enumerate(rest) if not ln.startswith(" ")), 0):]
    if code:
        return "It did not render. The error:\n\n    " + "\n    ".join(lines[-6:])
    if lines:
        return "It rendered, with these lettering warnings:\n\n    " + "\n    ".join(lines)
    return "It rendered, with no warnings."


def lint_count(stderr: str) -> int:
    return sum(1 for ln in stderr.splitlines() if "panel " in ln and ".yaml" in ln)


# ---- processes -------------------------------------------------------------------------------------------------

def sh(cmd: list[str], cwd: Path | None = None, timeout: int = 120, stdin: str | None = None,
       env: dict[str, str] | None = None) -> tuple[int, str, str]:
    try:
        done = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout, env=env, errors="replace")
    except subprocess.TimeoutExpired:
        return 124, "", "timed out"
    return done.returncode, done.stdout, done.stderr


def bare_env() -> dict[str, str]:
    """The environment a model's program runs in: no tokens or credentials from this shell."""
    return {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}


def missing_tools() -> list[str]:
    """The commands a run needs and can't find. Asked before the first call, so no billed call is lost to one."""
    return [name for name, there in (("claude", shutil.which("claude")), ("rsvg-convert", shutil.which("rsvg-convert")),
                                     (COMICSPEC, Path(COMICSPEC).exists())) if not there]


def ask(model: str, content: list[dict[str, Any]], cwd: Path) -> tuple[dict[str, Any] | None, str]:
    """One call to a model with no tools, settings, skills or MCP servers: its result object, or None and why."""
    message = json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n"
    cwd.mkdir(parents=True, exist_ok=True)      # an empty folder, so the call finds no project files
    code, out, err = sh(["claude", "-p", "--model", MODELS[model], "--system-prompt", SYSTEM, "--tools", "", "--strict-mcp-config",
                         "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence",
                         "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
                        cwd=cwd, timeout=1500, stdin=message)
    result = None
    for line in out.splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict) and item.get("type") == "result":
            result = item
    return result, (err or out)[-300:]


def usage(result: dict[str, Any]) -> Record:
    u = result.get("usage") or {}
    return {
        "api_s": round((result.get("duration_api_ms") or 0) / 1000, 1),
        "input": sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
        "output": u.get("output_tokens"),
        "thinking": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
        "stop": result.get("stop_reason"),
        "cost_usd": result.get("total_cost_usd"),
    }


def fresh(folder: Path) -> tuple[Path, Path]:
    """The SVG and PNG a render writes in a folder, with any left by an earlier try removed."""
    svg, png = folder / "three-eyes.svg", folder / "three-eyes.png"
    for old in (svg, png):
        old.unlink(missing_ok=True)
    return svg, png


def render_spec(spec: Path, folder: Path) -> Record:
    """Render a spec to SVG and PNG beside it, and say how it went."""
    svg, png = fresh(folder)
    code, out, err = sh([COMICSPEC, "render", str(spec), "-o", str(svg)], cwd=ROOT)
    if code or not svg.exists():
        return {"status": "render_failed", "error": renderer_said(code or 1, err or out, str(spec))[-300:]}
    code, out, err = sh([COMICSPEC, "render", str(spec), "-o", str(png)], cwd=ROOT)
    if code or not png.exists():
        return {"status": "render_failed", "error": "no PNG: " + (err or out).strip()[-280:]}
    text = svg.read_text()
    return {"status": "ok", "lint": lint_count(err), "lines": lines_present(text), "plain": is_plain(text), "svg_bytes": len(text.encode())}


def render_file(route: str, body: str, folder: Path) -> Record:
    """Write a reply's file and draw it: a spec through comicspec, a program by running it, an SVG as it is."""
    if route.startswith("spec"):
        spec = folder / "three-eyes.yaml"
        spec.write_text(body)
        return render_spec(spec, folder)
    svg, png = fresh(folder)
    if route == "script":
        prog = folder / "prog.py"
        prog.write_text(body)
        # a model's program (see the module's note): -I and -S keep this venv's packages from it, as "standard library only" asks
        code, out, err = sh([sys.executable, "-I", "-S", str(prog), str(svg)], cwd=folder, timeout=60, env=bare_env())
        if code or not svg.exists():
            return {"status": "render_failed", "error": (err.strip().splitlines() or ["no file written"])[-1][-300:]}
    else:
        svg.write_text(body)
    code, out, err = sh(["rsvg-convert", str(svg), "-o", str(png)])
    if code or not png.exists():
        return {"status": "render_failed", "error": err.strip()[-300:]}
    text = svg.read_text()
    return {"status": "ok", "lines": lines_present(text), "plain": is_plain(text), "svg_bytes": len(text.encode())}


def answer(model: str, route: str, content: list[dict[str, Any]], folder: Path, cwd: Path) -> Record:
    """Make one call, keep its result object, and render the file it replied with."""
    folder.mkdir(parents=True, exist_ok=True)
    started = time.time()
    result, why = ask(model, content, cwd)
    wall = {"wall_s": round(time.time() - started, 1)}
    if result is None:
        return {**wall, "status": "call_failed", "error": why}
    (folder / "call.json").write_text(json.dumps(result))
    (folder / "prompt.md").write_text("".join(c["text"] for c in content if c["type"] == "text"))
    rec = {**wall, **usage(result)}
    if result.get("is_error"):
        return {**rec, "status": "call_error", "error": str(result.get("result"))[-300:]}
    body = block(str(result.get("result") or ""))
    if body is None:
        return {**rec, "status": "no_block"}
    try:
        drawn = render_file(route, body, folder)
    except (OSError, UnicodeError) as e:        # the call is paid for: keep its record whatever the render does
        drawn = {"status": "render_failed", "error": f"{type(e).__name__}: {e}"[-300:]}
    return {**rec, "file_bytes": len(body.encode()), **drawn}


# ---- the two arms ----------------------------------------------------------------------------------------------

def first_call(out: Path, model: str, route: str, n: int) -> Record:
    rec = answer(model, route, [{"type": "text", "text": prompt(route)}], out / model / route / str(n), out / "_cwd")
    return {"model": model, "route": route, "n": n, **rec}


def repair_call(run: Path, out: Path, first: Record, variant: str) -> Record:
    """Send a first call's spec back to its model with what the renderer said, and with the PNG when `variant`
    is `image`."""
    model, route, n = first["model"], first["route"], first["n"]
    folder = run / model / route / str(n)
    spec = folder / "three-eyes.yaml"
    with tempfile.TemporaryDirectory() as tmp:      # nothing is written into the finished run
        code, o, e = sh([COMICSPEC, "render", str(spec), "-o", str(Path(tmp) / "check.svg")], cwd=ROOT)
    text = spec.read_text()
    asked = folder / "prompt.md"                    # the prompt as the first call had it, not as the files are now
    ask_text = (asked.read_text() if asked.exists() else prompt(route)) + REPAIR.format(spec=text if text.endswith("\n") else text + "\n",
                                             said=renderer_said(code, e or o, str(spec)), look=LOOK if variant == "image" else "")
    content: list[dict[str, Any]] = [{"type": "text", "text": ask_text}]
    if variant == "image":
        data = base64.b64encode((folder / "three-eyes.png").read_bytes()).decode()
        content.insert(0, {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}})
    rec = answer(model, route, content, out / model / route / str(n) / variant, out / "_cwd")
    return {"model": model, "route": route, "n": n, "variant": variant, "first": first["status"], "first_lint": first.get("lint"), **rec}


def records(path: Path) -> list[Record]:
    """A results file's records. A last line cut short by a stopped run is dropped; its call will be made again."""
    if not path.exists():
        return []
    recs = []
    for line in path.read_text().splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            recs.append(rec)
    return recs


def finished(recs: list[Record], keys: tuple[str, ...]) -> set[tuple[Any, ...]]:
    """The calls that needn't be made again: every one but those where the call itself failed."""
    return {tuple(r.get(k) for k in keys) for r in recs if r.get("status") not in ("call_failed", "call_error")}


def run_jobs(models: list[str], routes: list[str], repeats: int, done: set[tuple[Any, ...]]) -> list[tuple[str, str, int]]:
    """The first calls still to make: a repeat at a time, so a run that stops early has covered every cell."""
    return [(m, r, n) for n in range(1, repeats + 1) for r in routes for m in models if (m, r, n) not in done]


def repair_jobs(firsts: list[Record], done: set[tuple[Any, ...]]) -> list[tuple[Record, str]]:
    """The repair calls still to make: every spec that got as far as the renderer goes back with text, and each
    that rendered goes back with its picture too (one that didn't has no picture to send)."""
    specs = [r for r in firsts if str(r.get("route", "")).startswith("spec") and r.get("status") in ("ok", "render_failed")]
    return [(r, v) for v in ("text", "image") for r in specs
            if (v == "text" or r["status"] == "ok") and (r["model"], r["route"], r["n"], v) not in done]


def work(jobs: list[tuple[Any, ...]], call: Callable[..., Record], results: Path, workers: int, label: Callable[[Record], str]) -> None:
    """Make the calls, `workers` at a time, appending each record and printing a progress line as it lands."""
    total, lock, started, count = len(jobs), threading.Lock(), time.time(), [0]
    print(f"{total} calls to make", flush=True)

    def one(job: tuple[Any, ...]) -> None:
        rec = call(*job)
        with lock:
            count[0] += 1
            with results.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            gone = time.time() - started
            bar = "#" * round(30 * count[0] / total) + "." * (30 - round(30 * count[0] / total))
            print(f"[{bar}] {count[0]}/{total}  {gone / 60:4.1f} min gone, about {gone / count[0] * (total - count[0]) / 60:4.1f} left  {label(rec)}",
                  flush=True)

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, jobs))
    print("finished", flush=True)


def names(given: str, known: tuple[str, ...], what: str) -> list[str]:
    picked = list(dict.fromkeys(x.strip() for x in given.split(",") if x.strip()))     # a name given twice is one name
    if not picked:
        raise SystemExit(f"name {what}: one or more of {', '.join(known)}")
    for x in picked:
        if x not in known:
            raise SystemExit(f"{what} must be among {', '.join(known)}, not {x!r}")
    return picked


def outside(path: str) -> Path:
    """An output folder, refused inside the repository: see the module's note."""
    out = Path(path).resolve()
    if out == ROOT or ROOT in out.parents:
        raise SystemExit(f"{out} is inside the repository: give a folder outside it")
    return out


def ready() -> None:
    lacking = missing_tools()
    if lacking:
        raise SystemExit("not found: " + ", ".join(lacking))


def cmd_run(a: argparse.Namespace) -> None:
    out = outside(a.out)
    models, routes = names(a.models, tuple(MODELS), "a model"), names(a.routes, ROUTES, "a route")
    ready()
    out.mkdir(parents=True, exist_ok=True)
    results = out / "results.jsonl"
    done = finished(records(results), ("model", "route", "n"))
    jobs: list[tuple[Any, ...]] = [(out, *job) for job in run_jobs(models, routes, a.repeats, done)]
    work(jobs, first_call, results, a.workers,
         lambda r: f"{r['model']:6} {r['route']:10} #{r['n']} {r.get('status')} out={r.get('output')} {r.get('api_s')}s")


def cmd_repair(a: argparse.Namespace) -> None:
    run, out = Path(a.run).resolve(), outside(a.out)
    if run == out:
        raise SystemExit("RUN and OUT are the same folder: give the repairs a folder of their own")
    firsts = records(run / "results.jsonl")
    if not firsts:
        raise SystemExit(f"no results in {run / 'results.jsonl'}")
    ready()
    out.mkdir(parents=True, exist_ok=True)
    results = out / "results.jsonl"
    done = finished(records(results), ("model", "route", "n", "variant"))
    jobs: list[tuple[Any, ...]] = [(run, out, r, v) for r, v in repair_jobs(firsts, done)]
    work(jobs, repair_call, results, a.workers,
         lambda r: f"{r['model']:6} {r['route']:10} #{r['n']} {r['variant']:5} {r.get('first')}->{r.get('status')} lint {r.get('first_lint')}->{r.get('lint')}")


def cmd_shuffle(a: argparse.Namespace) -> None:
    """Copy every three-eyes.png under the given folders to OUT as 01.png, 02.png, ... in a seeded random order,
    with the brief and the checklist. The key, which says which is which, goes to --key, by default OUT.key.json
    beside the folder and not in it: put it where the judge can't read it."""
    out = Path(a.out).resolve()
    pngs = sorted(p for d in a.dirs for p in Path(d).resolve().rglob("three-eyes.png"))
    if not pngs:
        raise SystemExit("no three-eyes.png under " + ", ".join(a.dirs))
    out.mkdir(parents=True, exist_ok=True)
    random.Random(a.seed).shuffle(pngs)
    width = max(2, len(str(len(pngs))))
    key = {}
    for i, png in enumerate(pngs, 1):
        shutil.copy(png, out / f"{i:0{width}d}.png")
        key[f"{i:0{width}d}"] = str(png)
    for name in ("brief.md", "checklist.md"):
        shutil.copy(DATA / name, out / name)
    where = Path(a.key).resolve() if a.key else out.with_name(out.name + ".key.json")
    if out in where.parents:
        raise SystemExit("--key is inside the judge's folder: put it elsewhere")
    where.write_text(json.dumps(key, indent=1) + "\n")
    print(f"{len(pngs)} strips in {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="one call per route, model and repeat")
    p.add_argument("out")
    p.add_argument("--models", default=",".join(MODELS))
    p.add_argument("--routes", default=",".join(ROUTES))
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--workers", type=int, default=4)
    p.set_defaults(go=cmd_run)
    p = sub.add_parser("repair", help="each spec of a finished run back to its model once")
    p.add_argument("run")
    p.add_argument("out")
    p.add_argument("--workers", type=int, default=4)
    p.set_defaults(go=cmd_repair)
    p = sub.add_parser("shuffle", help="a run's PNGs, unlabelled and shuffled, for a judge")
    p.add_argument("out")
    p.add_argument("dirs", nargs="+")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--key", help="where to write the key (default: OUT.key.json, beside OUT)")
    p.set_defaults(go=cmd_shuffle)
    a = ap.parse_args()
    for flag in ("repeats", "workers"):
        if getattr(a, flag, 1) < 1:
            ap.error(f"--{flag} must be 1 or more")
    a.go(a)


if __name__ == "__main__":
    main()
