"""A trial of moving strips: panel 8 of *Retirada* acted out in 5 s, every frame drawn by comicspec, as an MP4.

    .venv/bin/python scripts/motion_test.py -o out/retirada-8.mp4

A frame is the panel at a time in seconds: `panel_at` gives the spec's own panel with its poses moved, and
`frame` draws it. The last one is the panel as the strip prints it. Needs rsvg-convert and ffmpeg. The times and
poses are written here, since the spec format has no keys for them."""
import argparse
import copy
import math
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from comicspec.figure import DEF
from comicspec.layout import layout
from comicspec.png import FONTS_CONF, rsvg_command
from comicspec.spec import _pose, load, to_svg

ROOT = Path(__file__).resolve().parents[1]
SPEC, PANEL = ROOT / "specs" / "retirada.yaml", 8
SECONDS, FPS, SIZE = 5, 24, 1080
BORDER = "#F4F1EC"
TAIL = re.compile(r'<path d="M\S+ \S+ Q\S+ \S+ (\S+) (\S+) Q')   # a balloon's tail, up to its tip
TALK = ("open", "smile", "grin", "o", "grin", "open", "smile", "grin")   # one mouth each 1/8 s while she speaks

# when each thing happens, in seconds
TOM_RAISES, LUCIA_TURNS, LUCIA_KNOWS, LUCIA_RAISES, SHE_SPEAKS, ALL_SETTLE = .5, 1.4, 2.0, 2.2, 2.6, 4.6
TOM_BLINKS, LUCIA_BLINKS = (.25, 3.2), (.4, 1.4)


def ease(t: float, start: float, length: float) -> float:
    """How far through a move from `start` a time is, from 0 to 1, slow at both ends."""
    u = min(1.0, max(0.0, (t - start)/length))
    return u*u*(3 - 2*u)


def between(a: float, b: float, u: float) -> float:
    return a + (b - a)*u


def arms(rest: tuple[float, float], up: tuple[float, float], t: float, start: float) -> tuple[float, float]:
    """An arm lifted from `rest` to `up` from `start`, elbow bent on the way, its forearm then waving until everyone
    settles."""
    lifted = ease(t, start, .5)
    swing = 20*math.sin(2*math.pi*1.7*(t - start - .4))*ease(t, start + .3, .3)*(1 - ease(t, ALL_SETTLE - .4, .4))
    elbow = math.copysign(75, up[1])*math.sin(math.pi*lifted)
    return between(rest[0], up[0], lifted) + swing*.15, between(rest[1], up[1], lifted) + elbow + swing


def blinking(t: float, *starts: float) -> bool:
    return any(start <= t < start + .13 for start in starts)


def panel_at(spec: dict[str, Any], t: float) -> dict[str, Any]:
    """The panel at `t` seconds."""
    panel = copy.deepcopy(spec["panels"][PANEL - 1])
    tom, lucia = panel["figures"]
    cast = spec["cast"]

    def waving(own: dict[str, Any], start: float) -> dict[str, Any]:   # the arm keys of a figure that waves from `start`
        up, rest = {**DEF, **_pose(cast, own)}, {**DEF, **_pose(cast, {"who": own["who"]})}
        arm = "A" if tuple(up["armA"]) != tuple(rest["armA"]) else "B"
        other = "B" if arm == "A" else "A"
        moved = arms(rest["arm" + arm], up["arm" + arm], t, start)
        return {"arm" + arm: list(moved), "arm" + other: list(rest["arm" + other]),
                "hand" + arm: up["hand" + arm] if t > start + .15 else rest["hand" + arm]}

    if t >= ALL_SETTLE:
        return panel
    settling = 1 - ease(t, ALL_SETTLE - .5, .5)
    tom_now = {k: v for k, v in tom.items() if k != "pose"} | waving(tom, TOM_RAISES) | {
        "lean": 4*ease(t, TOM_RAISES, .5)*settling}
    if blinking(t, *TOM_BLINKS):
        tom_now["eyes"] = "closed"
    end = _pose(cast, lucia)
    turn = ease(t, LUCIA_TURNS, .6)
    lucia_now = {k: v for k, v in lucia.items() if k not in ("pose", "mood")} | waving(lucia, LUCIA_RAISES) | {
        "hyaw": between(62, end["hyaw"], turn),                        # the head leads
        "yaw": between(38, end["yaw"], ease(t, LUCIA_TURNS + .12, .65)),   # and the body follows
        "lean": -3*ease(t, LUCIA_RAISES, .5)*settling,
        "pitch": 9*math.sin(math.pi*turn)}                                 # the chin dips half way round
    if t >= LUCIA_KNOWS:
        lucia_now |= {"mood": lucia["mood"]} | ({"mouth": "smile"} if t < SHE_SPEAKS else {})
    elif blinking(t, *LUCIA_BLINKS):
        lucia_now["eyes"] = "closed"
    if SHE_SPEAKS <= t < SHE_SPEAKS + len(TALK)/8:
        lucia_now["mouth"] = TALK[int((t - SHE_SPEAKS)*8)]
    return {**panel, "figures": [tom_now, lucia_now], "balloons": panel["balloons"] if t >= SHE_SPEAKS else []}


def alone(spec: dict[str, Any], panel: dict[str, Any]) -> dict[str, Any]:
    """A spec of one panel, at the size it has on the strip's page."""
    page = spec["page"]
    boxes, _ = layout(page["tiers"], page["width"], page["gutter_x"], page["gutter_y"])
    _, _, w, h = boxes[PANEL - 1]["bbox"]
    return {k: v for k, v in spec.items() if k != "mobile"} | {
        "page": {**page, "width": w, "tiers": [{"h": h, "panels": [{"w": 1}]}]}, "panels": [panel]}


def lettered(svg: str) -> tuple[str, str]:
    """A one-panel page's svg in two: what is drawn up to its border, and the balloon that follows."""
    at = svg.index("</path>", svg.rindex(f'stroke="{BORDER}"')) + len("</path>")
    return svg[:at], svg[at:].removesuffix("</svg>")


def frame(spec: dict[str, Any], t: float) -> str:
    """The panel at `t` seconds as an svg. Its balloon is the printed one, growing from its tail's tip."""
    drawn, _ = lettered(to_svg(alone(spec, panel_at(spec, t))))
    if t < SHE_SPEAKS:
        return drawn + "</svg>"
    _, balloon = lettered(to_svg(alone(spec, spec["panels"][PANEL - 1])))
    grown = 1.08*ease(t, SHE_SPEAKS - 1/FPS, .17) - .08*ease(t, SHE_SPEAKS + .13, .12)
    if grown < 1 or t < SHE_SPEAKS + .25:
        tip = TAIL.findall(balloon)[0]
        balloon = (f'<g transform="translate({tip[0]} {tip[1]}) scale({grown:.3f}) translate(-{tip[0]} -{tip[1]})">'
                   f"{balloon}</g>")
    return drawn + balloon + "</svg>"


def write_mp4(svgs: list[str], dest: Path) -> None:
    """The frames as an MP4, `SIZE` pixels square. A frame like the one before it is drawn once."""
    with tempfile.TemporaryDirectory() as tmp:
        names = {svg: Path(tmp) / f"{i}.png" for i, svg in enumerate(dict.fromkeys(svgs))}

        def draw(svg: str) -> None:
            source = names[svg].with_suffix(".svg")
            source.write_text(svg)
            argv, env = rsvg_command(source, names[svg], FONTS_CONF, os.environ)
            subprocess.run([*argv, "--width", str(SIZE), "--keep-aspect-ratio"], env=env, check=True)

        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
            list(pool.map(draw, names))
        for i, svg in enumerate(svgs):
            os.link(names[svg], Path(tmp) / f"f{i:04}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%04d.png",
                        "-vf", f"pad={SIZE}:{SIZE}:-1:-1:color=0x141418,scale=out_color_matrix=bt709,format=yuv420p",
                        "-c:v", "libx264", "-crf", "16", "-tune", "animation", "-movflags", "+faststart",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(dest)], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Act out panel 8 of Retirada as an MP4.")
    parser.add_argument("-o", "--output", type=Path, default=ROOT / "out" / "retirada-8.mp4")
    dest = parser.parse_args().output
    dest.parent.mkdir(parents=True, exist_ok=True)
    spec = load(SPEC)
    write_mp4([frame(spec, i/FPS) for i in range(SECONDS*FPS)], dest)
    print(dest)


if __name__ == "__main__":
    main()
