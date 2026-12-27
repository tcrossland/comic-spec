"""Weather drawn over a scene. `rain`: seeded streaks falling across everything a panel can show, and rings where
drops land on the ground. Put it in a page layer above the figures and one declaration rains on every panel the
layer names. Scene space is ~620 x 460, ground at y=425."""
import math
import random
lazy from collections.abc import Callable

from .collage import _hex, _number
from .geometry import Markup, E, P, f
from .shore import flag

GROUND = 425
RAIN = "#CFE0F2"
# the box the streaks are scattered over, as wide as a page-wide panel sees at zoom 0.65 with its camera near x 310, and how
# many fall in it at `intensity` 1: about 290 across a panel at zoom 1
LEFT, TOP, RIGHT, BOTTOM = -700, -300, 1320, 700
STREAKS = 1900
RINGS = 150   # the splashes along the ground at `intensity` 1, in the same span


def rain(intensity: float = .5, slant: float = 12, seed: float = 1, color: str = RAIN, splash: bool = True,
         ground: float = GROUND) -> Markup:
    """Rain over the whole scene: `intensity` from 0 (none) to 1 (a downpour), falling `slant` degrees off the
    vertical (from -60 to 60, above 0 blown to the right as it falls), in `color`. Two depths of streak, the far
    ones finer and shorter. `splash` draws rings where drops land on `ground`. `seed` scatters them, so two layers
    of rain with different seeds don't fall in step."""
    intensity = _number("rain", "intensity", intensity, 0, 1)
    slant, seed = _number("rain", "slant", slant, -60, 60), _number("rain", "seed", seed, -1e9, 1e9)
    color, splash, ground = _hex("rain", "color", color), flag("rain", "splash", splash), _number("rain", "ground", ground, -10000, 10000)
    rnd = random.Random(f"rain{seed}")
    dx, dy = math.sin(math.radians(slant)), math.cos(math.radians(slant))
    near: list[str] = []
    far: list[str] = []
    for i in range(round(STREAKS*intensity)):
        x, y = rnd.uniform(LEFT, RIGHT), rnd.uniform(TOP, BOTTOM)
        to, length = (near, rnd.uniform(22, 38)) if i % 3 == 0 else (far, rnd.uniform(10, 20))
        to.append(f"M{f(x)} {f(y)} l{f(dx*length)} {f(dy*length)}")
    art = ""
    if far:
        art += P(" ".join(far), stroke=color, sw=.8, opacity=".45")
    if near:
        art += P(" ".join(near), stroke=color, sw=1.5, opacity=".7")
    if splash:
        for _ in range(round(RINGS*intensity)):
            x, y, r = rnd.uniform(LEFT, RIGHT), ground + rnd.uniform(-2, 30), rnd.uniform(2.5, 6)
            art += E("ellipse", cx=f(x), cy=f(y), rx=f(r), ry=f(r*.32), fill="none", stroke=color, stroke_width=.9, opacity=".6")
    return art


WEATHER_PROPS: frozendict[str, Callable[..., Markup]] = frozendict(rain=rain)
