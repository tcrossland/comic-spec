"""Named poses: `pose: wave` sets a figure's arms and hands at once. Each pose picks its arm from `yaw` as
CLAUDE.md's near-arm rule says: a raised hand goes on the far arm, so it never crosses the face, and a hand that
points or covers the face goes on the near arm. At yaw 0 the near arm is the one on the side the figure would turn
to, `B` on the reader's right, and so it stays until the figure has turned far enough for the drawing to put one
arm in front of the other. Seen from behind, it is the arm on the side the figure turns to, `A`."""
import math
lazy from typing import Any

from .figure import DEF, HEAD_UP, NECK, reach, shaped, widths
from .geometry import Params, Point, cs, sn
from .held import entries

POSES = ("point", "wave", "shrug", "arms-crossed", "facepalm", "hands-on-hips")
POSE_KEYS = ("armA", "armB", "handA", "handB", "pocket")   # what a pose sets; the same keys given beside it win
# leg poses, `legs: sit`: each leg posed in the body (figure.LEG_KEYS), the same for both, mirrored by side
LEG_POSES: frozendict[str, frozendict[str, float]] = frozendict({
    "sit": frozendict(forward=90, knee=90),                        # on a chair, feet on the floor
    "floor": frozendict(forward=90, knee=0),                       # on the floor, legs out in front
    "crouch": frozendict(forward=120, knee=140, out=15),           # on the feet, knees up
    "cross-legged": frozendict(forward=80, out=45, turn=65, knee=150),   # shins crossed in front, feet under them
    "lotus": frozendict(forward=95, out=55, turn=90, knee=160),    # knees wide and level, each foot on the other thigh
})


def _arms(q: Params) -> tuple[int, str, str, dict[str, Point], dict[str, int]]:
    """For a figure's keys: the way it faces (1 right, -1 left; 1 facing the reader), its near and far arms, each
    shoulder, and the side of the body each arm is on (1 right, -1 left). Side on, where the shoulders meet, the
    near arm counts as behind the way it faces and the far arm ahead of it, as they are just short of side on."""
    sY, cY = sn(q["yaw"]), cs(q["yaw"])
    k, chest = widths(q)[3], 3*sY
    facing = 1 if sY >= 0 else -1
    sh = {"A": (-21*cY*k + chest, -66.0), "B": (21*cY*k + chest, -66.0)}
    if 21*abs(sY)*k < 2:   # `figure` draws both arms alike here, front or back: take the one on the facing side
        near = "A" if (sh["A"][0] - chest)*facing > 0 else "B"
    else:
        near = "A" if sY > 0 else "B"
    far = "B" if near == "A" else "A"
    side = {}
    for w in ("A", "B"):
        rel = sh[w][0] - chest
        side[w] = (1 if rel > 0 else -1) if abs(rel) > .5 else (-facing if w == near else facing)
    return facing, near, far, sh, side


def pose_keys(name: str, q: Params) -> dict[str, Any]:
    """The keys pose `name` sets for a figure whose other keys are `q` (DEF and its own, `shape` expanded). A
    cardboard cutout is posed at the yaw it is drawn at: 0 for its back, side on for its edge."""
    match q.get("cutout"):
        case "back":
            q = {**q, "yaw": 0, "hyaw": 0}
        case "edge":
            q = {**q, "yaw": 90 if q["yaw"] > 0 else -90, "hyaw": None}
    facing, near, far, sh, side = _arms(q)
    rest = {"armA": DEF["armA"], "armB": DEF["armB"], "pocket": None}
    match name:
        case "point":   # the near arm straight out the way the figure faces
            return {**rest, "arm" + near: (facing*92, 0), "hand" + near: "point"}
        case "wave":   # the far hand raised beside the head
            return {**rest, "arm" + far: (side[far]*130, side[far]*30), "hand" + far: "open"}
        case "shrug":   # elbows at the sides, forearms out, palms up
            return {**rest, **{"arm" + w: (side[w]*30, side[w]*70) for w in "AB"}, "handA": "open", "handB": "open"}
        case "arms-crossed":
            if abs(cs(q["yaw"])) > .3:   # each forearm across the body, the fist 8 past the middle
                arms = {}
                for w in "AB":   # the elbow comes in for broad shoulders, so the forearms still cross
                    rel = abs(sh[w][0] - 3*sn(q["yaw"]))
                    upper = math.degrees(math.asin(max(-1, min(1, (32*sn(105) - 8 - rel)/34))))
                    arms["arm" + w] = (side[w]*upper, -side[w]*(105 + upper))
            else:   # side on, both forearms forward
                arms = {"arm" + w: (facing*5, facing*95) for w in "AB"}
            return {**rest, **arms, "handA": "fist", "handB": "fist"}
        case "facepalm":   # the near hand over the face
            H = q["hyaw"] if q["hyaw"] is not None else q["yaw"]
            size = q["head_size"]
            face = (1.5*sn(q["yaw"]) + 12*size*sn(H), NECK - (HEAD_UP - 4)*size)
            return {**rest, "arm" + near: reach(sh[near], face, out=side[near]), "hand" + near: "open"}
        case "hands-on-hips":
            return {"pocket": "both", "handA": None, "handB": None}
    raise AssertionError(name)   # `with_pose` checks the name


def with_pose(who: str, entry: Params, own: Params, d: Params) -> dict[str, Any]:
    """`d`, a figure's resolved keys, with its pose applied: the panel's `pose` (`own`), else its cast entry's.
    The pose's keys go over the cast entry's, except that keys given beside the pose, in the same layer, win, and
    so do the panel's. A `hands` given anywhere keeps its shape over the pose's. `pose` itself is dropped."""
    out = {k: v for k, v in d.items() if k != "pose"}
    layer = own if "pose" in own else entry
    name = layer.get("pose")
    if name is None:
        return out
    if not isinstance(name, str) or name not in POSES:
        raise ValueError(f"{who}: no pose {name!r}: use {', '.join(POSES)}")
    if out.get("kind") in ("ai", "cephalopod"):
        raise ValueError(f"{who}: a pose is for a person; a {out['kind']} sets its own "
                         f"{'state' if out['kind'] == 'ai' else 'arms'}")
    keys = pose_keys(name, {**DEF, **shaped(out)})
    for k, v in keys.items():
        if k not in own and k not in layer and k not in ("handA", "handB"):   # given beside the pose, or by the panel
            out[k] = v
    pocketed = {"A", "B"} if out.get("pocket") == "both" else {out.get("pocket")}
    holding = {h for _, which, _ in entries(out.get("hold")) for h in (("A", "B") if which == "both" else (which,))}
    for w in "AB":   # a hand shape yields to one given beside the pose, `hands`, a pocket or a held object
        k = "hand" + w
        if k in keys and k not in own and k not in layer:   # either way, it replaces the cast entry's
            yields = out.get("hands") is not None or w in pocketed or w in holding
            out[k] = None if yields else keys[k]
    return out


def with_legs(who: str, entry: Params, own: Params, d: Params) -> dict[str, Any]:
    """`d`, a figure's resolved keys, with its leg pose applied: the panel's `legs` (`own`), else its cast
    entry's. As with `pose`, a `legA` or `legB` given beside it, in the same layer, wins, and so does the
    panel's. `legs` itself is dropped."""
    out = {k: v for k, v in d.items() if k != "legs"}
    layer = own if "legs" in own else entry
    name = layer.get("legs")
    if name is None:
        return out
    if not isinstance(name, str) or name not in LEG_POSES:
        raise ValueError(f"{who}: no legs {name!r}: use {', '.join(LEG_POSES)}")
    if out.get("kind") in ("ai", "cephalopod"):
        raise ValueError(f"{who}: legs is for a person; a {out['kind']} has no legs to pose")
    for k in ("legA", "legB"):
        if k not in own and k not in layer:
            out[k] = dict(LEG_POSES[name])
    return out
