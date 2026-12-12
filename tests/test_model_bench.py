"""The model-alone benchmark's driver, scripts/model_bench.py: its prompts and its reading of replies and renders.

No test here calls a model: `ask` is replaced where a call would be made.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("model_bench", ROOT / "scripts" / "model_bench.py")
assert _spec and _spec.loader
mb = importlib.util.module_from_spec(_spec)
sys.modules["model_bench"] = mb
_spec.loader.exec_module(mb)


@pytest.fixture(autouse=True)
def no_real_calls(monkeypatch):
    """A test that reaches the model fails here, before anything is billed."""
    def refuse(*args, **kwargs):
        raise AssertionError("a test tried to call a model")
    monkeypatch.setattr(mb, "ask", refuse)


# ---- prompts ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("route", mb.ROUTES)
def test_every_route_s_prompt_ends_with_the_brief(route):
    brief = (mb.DATA / "brief.md").read_text()
    assert mb.prompt(route).endswith(brief)


def test_the_spec_routes_differ_only_in_their_reference():
    short, full = mb.prompt("spec-short"), mb.prompt("spec-full")
    tail = mb.CAST + "\n" + mb.TASKS["spec"] + (mb.DATA / "brief.md").read_text()
    assert short.endswith(tail) and full.endswith(tail)
    assert short.startswith((mb.DATA / "card.md").read_text())
    assert (ROOT / "docs" / "lettering.md").read_text() in full
    assert len(full) > 10 * len(short)


def test_the_other_routes_get_no_reference():
    for route in ("svg", "script"):
        assert mb.prompt(route).startswith("# Task")
        assert "comicspec" not in mb.prompt(route).split("# Brief")[0]


def test_an_unknown_route_is_refused():
    with pytest.raises(ValueError, match="route must be one of"):
        mb.prompt("crayon")


def test_the_card_s_example_is_a_spec_the_renderer_draws(tmp_path):
    """The card teaches by one example: it has to be right."""
    card = (mb.DATA / "card.md").read_text()
    example = mb.block(card.split("## Scene space")[0])
    assert example and example.startswith("title:")
    spec = tmp_path / "three-eyes.yaml"
    spec.write_text(example)
    got = mb.render_spec(spec, tmp_path)
    assert got["status"] == "ok", got
    assert got["plain"]


def test_the_brief_s_lines_are_the_ones_counted():
    brief = mb._squash((mb.DATA / "brief.md").read_text())
    for line in mb.LINES:
        assert mb._squash(line) in brief, line


def test_the_checklist_has_twelve_items():
    text = (mb.DATA / "checklist.md").read_text()
    assert [ln.split(".")[0] for ln in text.splitlines() if ln[:1].isdigit()] == [str(i) for i in range(1, 13)]


# ---- replies ---------------------------------------------------------------------------------------------------

def test_block_takes_the_last_fenced_block():
    reply = "First try:\n```yaml\na: 1\n```\nBetter:\n```yaml\na: 2\nb: 3\n```\n"
    assert mb.block(reply) == "a: 2\nb: 3\n"


def test_block_reads_any_language_tag_or_none():
    assert mb.block("```svg\n<svg/>\n```") == "<svg/>\n"
    assert mb.block("```\nplain\n```") == "plain\n"


def test_block_is_none_without_a_fence():
    assert mb.block("I could not draw that.") is None
    assert mb.block("```yaml\nnever closed") is None


def test_lines_present_joins_a_line_broken_over_text_elements():
    svg = ('<svg><text>A GLEEOK HAS THREE</text><text>EYES. KEESE AND HINOXES AND</text><text>FROXES HAVE ONE EYE.</text>'
           '<text>GANONDORF.</text><path d="M0 0"/></svg>')
    assert mb.lines_present(svg) == 2


def test_lines_present_reads_entities_curly_quotes_and_tspans():
    svg = ("<svg><text>WHAT&apos;S THE <tspan>DIFFERENCE?</tspan></text><text>…THEY’RE ALL LOOKING AT ME. "
           "EVEN YOUR <tspan font-style='italic'>NEW</tspan> ONE.</text></svg>")
    assert mb.lines_present(svg) == 2


def test_lines_present_ignores_text_outside_text_elements():
    assert mb.lines_present("<svg><title>GANONDORF.</title><desc>WHICH STAGE?</desc></svg>") == 0


@pytest.mark.parametrize("svg", [
    '<svg><foreignObject/></svg>',
    '<svg><script>1</script></svg>',
    '<svg><image href="data:image/png;base64,AAAA"/></svg>',
    '<svg><use href="https://example.org/a.svg#b"/></svg>',
    "<svg><use xlink:href='http://example.org/a.svg#b'/></svg>",
])
def test_is_plain_refuses_what_the_output_invariant_refuses(svg):
    assert not mb.is_plain(svg)


def test_is_plain_passes_local_references():
    assert mb.is_plain('<svg xmlns="http://www.w3.org/2000/svg"><defs><g id="a"/></defs><use href="#a"/></svg>')


# ---- what the renderer said ------------------------------------------------------------------------------------

def test_a_failed_render_is_told_as_its_error_without_the_traceback():
    output = ('Traceback (most recent call last):\n  File "/home/x/src/comicspec/spec.py", line 9, in render\n    raise ValueError(m)\n'
              "ValueError: layout has 7 panels but spec lists 6\nin /tmp/run/three-eyes.yaml\n")
    said = mb.renderer_said(1, output, "/tmp/run/three-eyes.yaml")
    assert said == "It did not render. The error:\n\n    ValueError: layout has 7 panels but spec lists 6"
    assert "/home/x" not in said


def test_a_yaml_error_keeps_the_lines_that_point_at_it():
    output = ('Traceback (most recent call last):\n  File "a.py", line 1, in f\n    g()\n'
              'yaml.constructor.ConstructorError: while constructing a mapping\n  in "<unicode string>", line 36, column 10:\n'
              "    - {&eye type: shape}\n       ^\nexpected a mapping for merging, but found scalar\n")
    said = mb.renderer_said(1, output, "/tmp/s.yaml")
    assert "line 36, column 10" in said and "expected a mapping for merging" in said
    assert 'File "a.py"' not in said


def test_lint_warnings_are_passed_on_with_the_path_shortened():
    output = '/tmp/run/three-eyes.yaml: panel 2, "GUESS…": tail ends on kai\'s head\n'
    said = mb.renderer_said(0, output, "/tmp/run/three-eyes.yaml")
    assert said == 'It rendered, with these lettering warnings:\n\n    spec.yaml: panel 2, "GUESS…": tail ends on kai\'s head'
    assert mb.lint_count(output) == 1


def test_a_clean_render_says_so():
    assert mb.renderer_said(0, "", "/tmp/s.yaml") == "It rendered, with no warnings."
    assert mb.lint_count("") == 0


# ---- records ---------------------------------------------------------------------------------------------------

def test_usage_sums_the_three_kinds_of_input():
    result = {"duration_api_ms": 1549, "stop_reason": "end_turn", "total_cost_usd": 0.25, "usage": {"input_tokens": 2, "cache_creation_input_tokens": 800, "cache_read_input_tokens": 30,
                                                 "output_tokens": 50, "output_tokens_details": {"thinking_tokens": 40}}}
    assert mb.usage(result) == {"api_s": 1.5, "input": 832, "output": 50, "thinking": 40, "stop": "end_turn", "cost_usd": 0.25}


def test_usage_survives_a_result_with_none():
    assert mb.usage({}) == {"api_s": 0.0, "input": 0, "output": None, "thinking": None, "stop": None, "cost_usd": None}


def test_only_a_failed_call_is_made_again():
    recs = [{"model": "haiku", "route": "svg", "n": 1, "status": "ok"},
            {"model": "haiku", "route": "svg", "n": 2, "status": "render_failed"},
            {"model": "haiku", "route": "svg", "n": 3, "status": "call_failed"},
            {"model": "opus", "route": "svg", "n": 1, "status": "call_error"},
            {"model": "opus", "route": "svg", "n": 2, "status": "no_block"}]
    assert mb.finished(recs, ("model", "route", "n")) == {("haiku", "svg", 1), ("haiku", "svg", 2), ("opus", "svg", 2)}


def test_records_of_a_missing_file_are_none(tmp_path):
    assert mb.records(tmp_path / "results.jsonl") == []


# ---- a call, with the model replaced ---------------------------------------------------------------------------

def _reply(text):
    return {"type": "result", "result": text, "is_error": False, "duration_api_ms": 1000,
            "usage": {"input_tokens": 10, "output_tokens": 20, "output_tokens_details": {"thinking_tokens": 5}}}


SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><rect width="40" height="20" fill="#fff"/>'
       "<text x='2' y='12' font-size='6'>GANONDORF.</text></svg>")


def test_a_typed_svg_is_written_drawn_and_checked(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("```svg\n" + SVG + "\n```"), ""))
    rec = mb.first_call(tmp_path, "haiku", "svg", 1)
    assert (rec["status"], rec["lines"], rec["plain"]) == ("ok", 1, True)
    assert (rec["model"], rec["route"], rec["n"], rec["output"], rec["thinking"]) == ("haiku", "svg", 1, 20, 5)
    folder = tmp_path / "haiku" / "svg" / "1"
    assert (folder / "three-eyes.png").stat().st_size > 0
    assert json.loads((folder / "call.json").read_text())["result"].startswith("```svg")


def test_a_program_is_run_to_make_its_svg(tmp_path, monkeypatch):
    prog = "import sys\nopen(sys.argv[1], 'w').write(" + repr(SVG) + ")\n"
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("```python\n" + prog + "```"), ""))
    rec = mb.first_call(tmp_path, "sonnet", "script", 2)
    assert (rec["status"], rec["lines"]) == ("ok", 1)


def test_a_program_that_fails_is_recorded_with_its_last_line(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("```python\nraise SystemExit('no pencils')\n```"), ""))
    rec = mb.first_call(tmp_path, "sonnet", "script", 1)
    assert (rec["status"], rec["error"]) == ("render_failed", "no pencils")


def test_a_spec_the_renderer_refuses_is_recorded_with_its_error(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("```yaml\ntitle: x\npage: {tiers: [{h: 100, panels: [{w: 1}]}]}\npanels: []\n```"), ""))
    rec = mb.first_call(tmp_path, "opus", "spec-short", 1)
    assert rec["status"] == "render_failed"
    assert "panel" in rec["error"] and "Traceback" not in rec["error"]


def test_a_reply_without_a_block_and_a_call_that_fails_are_told_apart(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("Sorry."), ""))
    assert mb.first_call(tmp_path, "haiku", "svg", 1)["status"] == "no_block"
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (None, "not signed in"))
    rec = mb.first_call(tmp_path, "haiku", "svg", 2)
    assert (rec["status"], rec["error"]) == ("call_failed", "not signed in")
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: ({**_reply("limit"), "is_error": True}, ""))
    assert mb.first_call(tmp_path, "haiku", "svg", 3)["status"] == "call_error"


def test_a_repair_sends_the_spec_the_renderer_s_words_and_the_picture(tmp_path, monkeypatch):
    run, out = tmp_path / "run", tmp_path / "repair"
    folder = run / "opus" / "spec-short" / "1"
    folder.mkdir(parents=True)
    example = mb.block((mb.DATA / "card.md").read_text().split("## Scene space")[0])
    (folder / "three-eyes.yaml").write_text(example)
    first = {"model": "opus", "route": "spec-short", "n": 1, **mb.render_spec(folder / "three-eyes.yaml", folder)}
    sent = []

    def ask(model, content, cwd):
        sent.append(content)
        return _reply("```yaml\n" + example + "```"), ""
    monkeypatch.setattr(mb, "ask", ask)

    text = mb.repair_call(run, out, first, "text")
    assert (text["variant"], text["first"], text["status"]) == ("text", "ok", "ok")
    assert [c["type"] for c in sent[0]] == ["text"]
    assert "# Your first spec" in sent[0][0]["text"] and "It rendered" in sent[0][0]["text"]
    assert "The picture above" not in sent[0][0]["text"]

    image = mb.repair_call(run, out, first, "image")
    assert image["status"] == "ok"
    assert [c["type"] for c in sent[1]] == ["image", "text"]
    assert sent[1][0]["source"]["media_type"] == "image/png"
    assert "The picture above" in sent[1][1]["text"]
    assert (out / "opus" / "spec-short" / "1" / "image" / "three-eyes.png").exists()


# ---- the judges' set -------------------------------------------------------------------------------------------

def _run_of(tmp_path, count):
    made = [f"m{i:02d}/svg/1" for i in range(count)]
    for name in made:
        (tmp_path / "run" / name).mkdir(parents=True)
        (tmp_path / "run" / name / "three-eyes.png").write_bytes(name.encode())
    return made


def test_shuffle_hides_which_strip_is_which(tmp_path):
    made = _run_of(tmp_path, 12)
    out = tmp_path / "judge"
    args = argparse.Namespace(out=str(out), dirs=[str(tmp_path / "run")], seed=4, key=None)
    mb.cmd_shuffle(args)
    numbered = [f"{i:02d}.png" for i in range(1, 13)]
    assert sorted(p.name for p in out.iterdir()) == [*numbered, "brief.md", "checklist.md"]
    order = [(out / n).read_bytes().decode() for n in numbered]
    assert sorted(order) == made and order != made                   # every strip once, and not in the order found
    key = json.loads((tmp_path / "judge.key.json").read_text())
    assert [Path(key[n[:2]]).parent.relative_to(tmp_path / "run").as_posix() for n in numbered] == order
    mb.cmd_shuffle(args)
    assert order == [(out / n).read_bytes().decode() for n in numbered]     # the same seed, the same order
    mb.cmd_shuffle(argparse.Namespace(out=str(out), dirs=[str(tmp_path / "run")], seed=5, key=None))
    assert order != [(out / n).read_bytes().decode() for n in numbered]


def test_shuffle_writes_its_key_where_it_is_told_but_not_in_the_judge_s_folder(tmp_path):
    _run_of(tmp_path, 3)
    out = tmp_path / "judge"
    mb.cmd_shuffle(argparse.Namespace(out=str(out), dirs=[str(tmp_path / "run")], seed=1, key=str(tmp_path / "elsewhere.json")))
    assert len(json.loads((tmp_path / "elsewhere.json").read_text())) == 3
    assert not (tmp_path / "judge.key.json").exists()
    with pytest.raises(SystemExit, match="inside the judge's folder"):
        mb.cmd_shuffle(argparse.Namespace(out=str(out), dirs=[str(tmp_path / "run")], seed=1, key=str(out / "key.json")))
    with pytest.raises(SystemExit, match="inside the judge's folder"):
        mb.cmd_shuffle(argparse.Namespace(out=str(out), dirs=[str(tmp_path / "run")], seed=1, key=str(out / "sub" / "key.json")))


def test_shuffle_with_nothing_to_judge_says_so(tmp_path):
    with pytest.raises(SystemExit, match="no three-eyes.png"):
        mb.cmd_shuffle(argparse.Namespace(out=str(tmp_path / "j"), dirs=[str(tmp_path)], seed=1, key=None))


@pytest.mark.parametrize("argv", [["run", "o", "--repeats", "0"], ["run", "o", "--workers", "0"], ["repair", "r", "o", "--workers", "-1"]])
def test_a_count_below_one_is_refused(argv, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["model_bench.py", *argv])
    with pytest.raises(SystemExit):
        mb.main()
    assert "must be 1 or more" in capsys.readouterr().err


def test_an_unknown_model_or_route_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="a model must be among"):
        mb.cmd_run(argparse.Namespace(out=str(tmp_path), models="gpt", routes="svg", repeats=1, workers=1))
    with pytest.raises(SystemExit, match="a route must be among"):
        mb.cmd_run(argparse.Namespace(out=str(tmp_path), models="haiku", routes="crayon", repeats=1, workers=1))


def test_a_name_given_twice_is_one_name_and_none_is_refused():
    assert mb.names("haiku,opus,haiku, opus", tuple(mb.MODELS), "a model") == ["haiku", "opus"]
    with pytest.raises(SystemExit, match="name a model"):
        mb.names(" , ", tuple(mb.MODELS), "a model")


# ---- which calls are made --------------------------------------------------------------------------------------

def test_run_jobs_cover_every_cell_a_repeat_at_a_time_and_skip_what_is_done():
    jobs = mb.run_jobs(["haiku", "opus"], ["svg", "script"], 2, {("opus", "svg", 1)})
    assert jobs == [("haiku", "svg", 1), ("haiku", "script", 1), ("opus", "script", 1),
                    ("haiku", "svg", 2), ("opus", "svg", 2), ("haiku", "script", 2), ("opus", "script", 2)]
    assert len(set(jobs)) == len(jobs)


def test_a_run_started_again_makes_only_the_calls_without_a_record(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "missing_tools", lambda: [])
    made = []

    def call(out, model, route, n):
        made.append((model, route, n))
        return {"model": model, "route": route, "n": n, "status": "call_failed" if (model, n) == ("opus", 2) else "ok"}
    monkeypatch.setattr(mb, "first_call", call)
    args = argparse.Namespace(out=str(tmp_path), models="haiku,opus,haiku", routes="svg", repeats=2, workers=1)
    mb.cmd_run(args)
    assert sorted(made) == [("haiku", "svg", 1), ("haiku", "svg", 2), ("opus", "svg", 1), ("opus", "svg", 2)]
    made.clear()
    mb.cmd_run(args)
    assert made == [("opus", "svg", 2)]                 # only the call that failed is made again
    assert len(mb.records(tmp_path / "results.jsonl")) == 5


def test_repair_jobs_send_a_picture_only_where_there_is_one():
    firsts = [{"model": "haiku", "route": "spec-short", "n": 1, "status": "ok"},
              {"model": "haiku", "route": "spec-full", "n": 1, "status": "render_failed"},
              {"model": "haiku", "route": "spec-full", "n": 2, "status": "no_block"},
              {"model": "haiku", "route": "spec-full", "n": 3, "status": "call_failed"},
              {"model": "haiku", "route": "svg", "n": 1, "status": "ok"},
              {"model": "haiku", "route": "script", "n": 1, "status": "render_failed"}]
    jobs = [(r["route"], r["n"], v) for r, v in mb.repair_jobs(firsts, set())]
    assert jobs == [("spec-short", 1, "text"), ("spec-full", 1, "text"), ("spec-short", 1, "image")]
    again = mb.repair_jobs(firsts, {("haiku", "spec-short", 1, "text"), ("haiku", "spec-short", 1, "image")})
    assert [(r["route"], v) for r, v in again] == [("spec-full", "text")]


def test_repair_refuses_its_own_folder_and_a_run_with_no_results(tmp_path):
    with pytest.raises(SystemExit, match="same folder"):
        mb.cmd_repair(argparse.Namespace(run=str(tmp_path), out=str(tmp_path), workers=1))
    with pytest.raises(SystemExit, match="no results in"):
        mb.cmd_repair(argparse.Namespace(run=str(tmp_path / "nothing"), out=str(tmp_path / "out"), workers=1))


@pytest.mark.parametrize("inside", [mb.ROOT, mb.ROOT / "out" / "bench"])
def test_an_output_folder_inside_the_repository_is_refused(inside):
    """A spec there would find the project's cast files, which the prompt says aren't there."""
    with pytest.raises(SystemExit, match="inside the repository"):
        mb.cmd_run(argparse.Namespace(out=str(inside), models="haiku", routes="svg", repeats=1, workers=1))
    with pytest.raises(SystemExit, match="inside the repository"):
        mb.cmd_repair(argparse.Namespace(run="/nowhere", out=str(inside), workers=1))


def test_a_missing_tool_stops_a_run_before_any_call(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "missing_tools", lambda: ["rsvg-convert"])
    with pytest.raises(SystemExit, match="not found: rsvg-convert"):
        mb.cmd_run(argparse.Namespace(out=str(tmp_path), models="haiku", routes="svg", repeats=1, workers=1))
    assert not (tmp_path / "results.jsonl").exists()


def test_missing_tools_names_what_is_not_there(monkeypatch):
    monkeypatch.setattr(mb.shutil, "which", lambda name: None if name == "claude" else "/bin/" + name)
    assert mb.missing_tools() == ["claude"]


def test_a_results_file_cut_short_loses_only_its_last_line(tmp_path):
    path = tmp_path / "results.jsonl"
    path.write_text('{"model": "haiku", "n": 1}\n\n{"model": "opus", "n": 2}\n{"model": "fab')
    assert mb.records(path) == [{"model": "haiku", "n": 1}, {"model": "opus", "n": 2}]


# ---- renders that go wrong after the call ----------------------------------------------------------------------

def test_a_render_that_raises_still_leaves_the_call_s_record(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("```svg\n" + SVG + "\n```"), ""))

    def gone(*args, **kwargs):
        raise FileNotFoundError("rsvg-convert")
    monkeypatch.setattr(mb, "render_file", gone)
    rec = mb.first_call(tmp_path, "haiku", "svg", 1)
    assert (rec["status"], rec["output"]) == ("render_failed", 20)
    assert "FileNotFoundError" in rec["error"]


def test_a_program_that_writes_nothing_is_not_passed_on_an_old_file(tmp_path, monkeypatch):
    folder = tmp_path / "sonnet" / "script" / "1"
    folder.mkdir(parents=True)
    (folder / "three-eyes.svg").write_text(SVG)
    (folder / "three-eyes.png").write_bytes(b"old")
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("```python\npass\n```"), ""))
    rec = mb.first_call(tmp_path, "sonnet", "script", 1)
    assert (rec["status"], rec["error"]) == ("render_failed", "no file written")
    assert not (folder / "three-eyes.png").exists()


def test_a_model_s_program_gets_neither_this_shell_s_secrets_nor_the_venv_s_packages(tmp_path, monkeypatch):
    monkeypatch.setenv("BENCH_SECRET", "hunter2")
    prog = ("import os, sys\n"
            "try:\n    import yaml\n    got = 'yaml'\nexcept ImportError:\n    got = 'none'\n"
            "open(sys.argv[1], 'w').write('<svg xmlns=\"http://www.w3.org/2000/svg\"><text>' + got + ' ' + "
            "os.environ.get('BENCH_SECRET', 'unset') + ' ' + os.getcwd() + '</text></svg>')\n")
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("```python\n" + prog + "```"), ""))
    rec = mb.first_call(tmp_path, "opus", "script", 1)
    assert rec["status"] == "ok", rec
    folder = tmp_path / "opus" / "script" / "1"
    text = (folder / "three-eyes.svg").read_text()
    assert "none unset" in text
    assert str(folder.resolve()) in text or str(folder) in text


def test_a_command_that_runs_too_long_is_reported_not_raised():
    assert mb.sh([sys.executable, "-c", "import time; time.sleep(5)"], timeout=1) == (124, "", "timed out")


def test_a_repair_asks_with_the_prompt_the_first_call_had(tmp_path, monkeypatch):
    run, out = tmp_path / "run", tmp_path / "repair"
    example = mb.block((mb.DATA / "card.md").read_text().split("## Scene space")[0])
    monkeypatch.setattr(mb, "ask", lambda model, content, cwd: (_reply("```yaml\n" + example + "```"), ""))
    first = mb.first_call(run, "opus", "spec-short", 1)
    folder = run / "opus" / "spec-short" / "1"
    assert (folder / "prompt.md").read_text() == mb.prompt("spec-short")
    (folder / "prompt.md").write_text("THE PROMPT AS IT WAS")
    before = sorted(p.name for p in folder.iterdir())
    sent = []

    def ask(model, content, cwd):
        sent.append(content)
        return _reply("```yaml\n" + example + "```"), ""
    monkeypatch.setattr(mb, "ask", ask)
    mb.repair_call(run, out, first, "text")
    assert sent[0][0]["text"].startswith("THE PROMPT AS IT WAS\n\n# Your first spec")
    assert sorted(p.name for p in folder.iterdir()) == before          # the finished run is left as it was
