"""Named poses: `pose: wave` sets a figure's arms and hands at once. Each pose picks its arm from `yaw` as
CLAUDE.md's near-arm rule says: a raised hand goes on the far arm, so it never crosses the face, and a hand that
points or covers the face goes on the near arm. At yaw 0 the near arm is the one on the side the figure would turn
to, `B` on the reader's right."""
lazy from typing import Any

from .figure import DEF, reach, shaped, widths
from .geometry import Params, Point, cs, sn

POSES = ("point", "wave", "shrug", "arms-crossed", "facepalm", "hands-on-hips")
POSE_KEYS = ("armA", "armB", "handA", "handB", "pocket")   # what a pose sets; the same keys given beside it win


def _arms(q: Params) -> tuple[int, str, str, dict[str, Point], dict[str, int]]:
    """For a figure's keys: the way it faces (1 right, -1 left; 1 facing the reader), its near and far arms, each
    shoulder, and the side of the body each arm is on (1 right, -1 left). Side on, where the shoulders meet, the
    near arm counts as behind the way it faces and the far arm ahead of it, as they are just short of side on."""
    sY, cY = sn(q["yaw"]), cs(q["yaw"])
    k, chest = widths(q)[3], 3*sY
    facing = 1 if sY >= 0 else -1
    near = "A" if sY > 0 else "B" if sY < 0 else ("B" if facing == 1 else "A")
    far = "B" if near == "A" else "A"
    sh = {"A": (-21*cY*k + chest, -66.0), "B": (21*cY*k + chest, -66.0)}
    side = {}
    for w in ("A", "B"):
        rel = sh[w][0] - chest
        side[w] = (1 if rel > 0 else -1) if abs(rel) > .5 else (-facing if w == near else facing)
    return facing, near, far, sh, side


def pose_keys(name: str, q: Params) -> dict[str, Any]:
    """The keys pose `name` sets for a figure whose other keys are `q` (DEF and its own, `shape` expanded)."""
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
            if abs(cs(q["yaw"])) > .3:   # each forearm across the body to the other elbow
                arms = {"arm" + w: (side[w]*8, -side[w]*113) for w in "AB"}
            else:   # side on, both forearms forward
                arms = {"arm" + w: (facing*5, facing*95) for w in "AB"}
            return {**rest, **arms, "handA": "fist", "handB": "fist"}
        case "facepalm":   # the near hand over the face
            H = q["hyaw"] if q["hyaw"] is not None else q["yaw"]
            face = (1.5*sn(q["yaw"]) + 12*sn(H), -100)
            return {**rest, "arm" + near: reach(sh[near], face, out=side[near]), "hand" + near: "open"}
        case "hands-on-hips":
            return {"pocket": "both"}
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
        if k in own or k in layer:
            continue   # given beside the pose, or by the panel
        if k in ("handA", "handB") and out.get("hands") is not None:
            continue
        out[k] = v
    return out
