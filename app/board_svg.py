"""Draw a board as an interactive picture (SVG inside a small HTML page).

- Hexes in their terrain color, labeled with the terrain name (so color is never
  the only clue), and a number token with its pips as dots (6 and 8 in red).
- Harbors as markers on the coast, with planks to the 2 corners they serve.
- Every corner is a dot sized by its production (bigger = more pips). The best
  spots get a gold ring.
- Hover (or tab to) a dot to see what that spot produces.

Built by our own code: no drawing library needed.
"""

import html
import json
import math

from catan.board.board import Board
from catan.board.dice import pips
from catan.board.grid import CORNER_POINTS, HEX_CENTERS, HEX_CORNERS
from catan.board.harbors import HARBOR_CORNERS
from catan.board.production import Spot, hex_pips

SIZE = 46  # pixels from a hex's center to its corners
UNIT_X = math.sqrt(3) / 2 * SIZE  # grid x steps are half a hex width
UNIT_Y = SIZE / 2  # grid y steps are a quarter of a hex height

TERRAIN_FILL = {
    "wood": "#2e7d32",
    "brick": "#c4512b",
    "sheep": "#8bc34a",
    "wheat": "#f2c230",
    "ore": "#9ea7ad",
    "desert": "#e3d5a6",
}
TERRAIN_TEXT = {  # label color with enough contrast on each fill
    "wood": "#ffffff",
    "brick": "#ffffff",
    "sheep": "#1d3b0f",
    "wheat": "#4a3600",
    "ore": "#1f2328",
    "desert": "#4a3f22",
}
WATER = "#1f6fb2"
SAND = "#f3e6bd"
RED = "#c62828"
INK = "#1f2328"
GOLD = "#f5b400"
# Rings for the Strategizer page: your spots, spots others took, spots others will likely take
MARKS = {"you": ("#d81b60", "none", "your spots"), "taken": (INK, "none", "taken"),
         "predicted": (INK, "4 3", "likely taken")}


def _px(point):
    x, y = point
    return x * UNIT_X, y * UNIT_Y


def _dot_radius(pips: int) -> float:
    """Dot area is proportional to pips (radius grows with the square root).

    So a 12-pip spot's dot has 4 times the area of a 3-pip spot's. Spots with
    0 pips still get a small 2px dot so they can be hovered.
    """
    return max(2.0, 2.6 * math.sqrt(pips))


def best_spot_ids(spots: list[Spot], top: int = 5) -> set[int]:
    """The `top` best spots by pips, plus any that tie with the last one."""
    ranked = sorted(spots, key=lambda s: -s.pips)
    if not ranked:
        return set()
    cutoff = ranked[min(top, len(ranked)) - 1].pips
    return {s.corner for s in spots if s.pips >= cutoff and s.pips > 0}


def _hexes(board: Board) -> list[str]:
    out = []
    for h, corners in enumerate(HEX_CORNERS):
        terrain = board.terrains[h]
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (_px(CORNER_POINTS[c]) for c in corners))
        cx, cy = _px(HEX_CENTERS[h])
        out.append(
            f'<polygon class="hex" points="{pts}" fill="{TERRAIN_FILL[terrain]}" '
            f'stroke="{SAND}" stroke-width="3" stroke-linejoin="round"/>'
        )
        out.append(
            f'<text x="{cx:.1f}" y="{cy - 0.5 * SIZE:.1f}" class="terrain" '
            f'fill="{TERRAIN_TEXT[terrain]}">{terrain}</text>'
        )
        number = board.numbers[h]
        if number is None:
            continue
        color = RED if number in (6, 8) else INK
        ty = cy + 0.08 * SIZE
        out.append(f'<circle class="token" cx="{cx:.1f}" cy="{ty:.1f}" r="{0.34 * SIZE:.1f}"/>')
        out.append(f'<text x="{cx:.1f}" y="{ty - 2.5:.1f}" class="number" fill="{color}">{number}</text>')
        pips = hex_pips(board, h)
        for i in range(pips):
            dx = (i - (pips - 1) / 2) * 3.6
            out.append(f'<circle cx="{cx + dx:.1f}" cy="{ty + 9:.1f}" r="1.2" fill="{color}"/>')
    return out


def _harbors(board: Board) -> list[str]:
    out = []
    for spot, (a, b) in enumerate(HARBOR_CORNERS):
        (ax, ay), (bx, by) = _px(CORNER_POINTS[a]), _px(CORNER_POINTS[b])
        mx, my = (ax + bx) / 2, (ay + by) / 2
        length = math.hypot(mx, my)
        hx, hy = mx + 34 * mx / length, my + 34 * my / length  # pushed out to sea
        kind = board.harbors[spot]
        generic = kind == "3:1"
        fill = "#ffffff" if generic else TERRAIN_FILL[kind]
        text = INK if generic else TERRAIN_TEXT[kind]
        out.append('<g class="harbor">')
        for px, py in ((ax, ay), (bx, by)):
            out.append(
                f'<line x1="{hx:.1f}" y1="{hy:.1f}" x2="{px:.1f}" y2="{py:.1f}" '
                f'stroke="#8d6e63" stroke-width="3" stroke-linecap="round"/>'
            )
        out.append(
            f'<rect x="{hx - 22:.1f}" y="{hy - 15:.1f}" width="44" height="30" rx="6" '
            f'fill="{fill}" stroke="{INK}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{hx:.1f}" y="{hy - 3:.1f}" class="harbor-ratio" fill="{text}">'
            f'{"3:1" if generic else "2:1"}</text>'
        )
        out.append(
            f'<text x="{hx:.1f}" y="{hy + 9:.1f}" class="harbor-kind" fill="{text}">'
            f'{"any" if generic else kind}</text>'
        )
        out.append("</g>")
    return out


def _spots(spots: list[Spot], best: set[int], show_numbers: bool, marks: dict[int, str]) -> list[str]:
    out = []
    for s in spots:
        x, y = _px(CORNER_POINTS[s.corner])
        r = _dot_radius(s.pips)
        out.append(f'<g class="spot" data-spot="{s.corner}">')
        if s.corner in marks:
            color, dash, _ = MARKS[marks[s.corner]]
            out.append(
                f'<circle class="mark {marks[s.corner]}" cx="{x:.1f}" cy="{y:.1f}" r="{r + 7:.1f}" fill="none" '
                f'stroke="{color}" stroke-width="4" stroke-dasharray="{dash}"/>'
            )
        if s.corner in best:
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 3.5:.1f}" fill="none" '
                f'stroke="{GOLD}" stroke-width="3"/>'
            )
        out.append(
            f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{INK}" '
            f'stroke="#ffffff" stroke-width="2"/>'
        )
        if show_numbers:
            out.append(f'<text x="{x + r + 2:.1f}" y="{y - r - 1:.1f}" class="spot-id">{s.corner}</text>')
        label = html.escape(f"Spot {s.corner}: {s.pips} pips", quote=True)
        out.append(
            f'<circle class="hit" cx="{x:.1f}" cy="{y:.1f}" r="13" tabindex="0" '
            f'role="button" aria-label="{label}"/>'
        )
        out.append("</g>")
    return out


def _spot_data(spots: list[Spot], best: set[int]) -> dict:
    return {
        str(s.corner): {
            "pips": s.pips,
            "perRoll": round(s.cards_per_roll, 2),
            "tiles": [[t, n, 0 if n is None else pips(n)] for t, n in s.tiles],
            "byResource": s.pips_by_resource,
            "harbor": s.harbor,
            "best": s.corner in best,
        }
        for s in spots
    }


def board_html(board: Board, spots: list[Spot], show_spot_numbers: bool = False,
               marks: dict[int, str] | None = None) -> str:
    """A self-contained HTML page with the board drawing and its hover details.

    marks (Strategizer page): spot -> "you", "taken" or "predicted", drawn as rings with a legend.
    """
    marks = marks or {}
    best = best_spot_ids(spots)
    parts = _hexes(board) + _harbors(board) + _spots(spots, best, show_spot_numbers, marks)
    data = json.dumps(_spot_data(spots, best)).replace("</", "<\\/")
    legend_dots = "".join(
        f'<span class="key"><svg width="26" height="26"><circle cx="13" cy="13" '
        f'r="{_dot_radius(p):.1f}" fill="{INK}" stroke="#fff" stroke-width="2"/></svg>{p} pips</span>'
        for p in (3, 7, 11)
    )
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  body {{ margin: 0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; background: transparent; }}
  #wrap {{ position: relative; max-width: 640px; margin: 0 auto; }}
  svg.board {{ width: 100%; height: auto; display: block; background: {WATER}; border-radius: 12px; }}
  .terrain {{ font-size: 10px; text-anchor: middle; dominant-baseline: middle; font-weight: 600; letter-spacing: .02em; }}
  .token {{ fill: #fbf6e9; stroke: #d8cba3; stroke-width: 1; }}
  .number {{ font-size: 15px; font-weight: 800; text-anchor: middle; dominant-baseline: middle; }}
  .harbor-ratio {{ font-size: 11px; font-weight: 800; text-anchor: middle; dominant-baseline: middle; }}
  .harbor-kind {{ font-size: 9px; text-anchor: middle; dominant-baseline: middle; }}
  .spot-id {{ font-size: 9px; font-weight: 700; fill: {INK}; paint-order: stroke; stroke: #fff; stroke-width: 3px; }}
  .hit {{ fill: transparent; cursor: pointer; outline: none; }}
  .spot.active .dot {{ stroke: {GOLD}; stroke-width: 3; }}
  #tip {{ position: absolute; pointer-events: none; background: #ffffff; color: {INK}; border: 1px solid #d0d7de;
          border-radius: 8px; padding: 8px 10px; font-size: 12px; line-height: 1.45; box-shadow: 0 4px 14px rgba(0,0,0,.18);
          min-width: 170px; }}
  #tip .v {{ font-size: 15px; font-weight: 800; }}
  #tip .muted {{ color: #57606a; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 14px; align-items: center; font-size: 12px; color: #57606a;
             margin: 8px 4px 0; }}
  .key {{ display: inline-flex; align-items: center; gap: 2px; }}
</style></head><body>
<div id="wrap">
  <svg class="board" viewBox="-300 -265 600 530" role="img" aria-label="Catan board with production per spot">
    {"".join(parts)}
  </svg>
  <div id="tip" hidden></div>
  <div class="legend">
    <span>Dot size = production:</span>{legend_dots}
    <span class="key"><svg width="26" height="26"><circle cx="13" cy="13" r="9" fill="none" stroke="{GOLD}" stroke-width="3"/></svg>best 5 spots (ties included)</span>
    {"".join(f'<span class="key"><svg width="26" height="26"><circle cx="13" cy="13" r="9" fill="none" stroke="{c}" stroke-width="3" stroke-dasharray="{d}"/></svg>{label}</span>' for kind, (c, d, label) in MARKS.items() if kind in marks.values())}
    <span>Hover or tab to a dot for details.</span>
  </div>
</div>
<script>
const SPOTS = {data};
const wrap = document.getElementById("wrap");
const tip = document.getElementById("tip");
function line(text, cls) {{
  const d = document.createElement("div");
  if (cls) d.className = cls;
  d.textContent = text;
  tip.appendChild(d);
}}
function show(g) {{
  const s = SPOTS[g.dataset.spot];
  tip.replaceChildren();
  line(s.pips + " pips", "v");
  const every = s.perRoll > 0 ? " (1 card every " + (1 / s.perRoll).toFixed(1) + " rolls)" : "";
  line(s.perRoll.toFixed(2) + " cards per roll" + every, "muted");
  line("Spot " + g.dataset.spot + (s.best ? ", one of the best spots" : ""), "muted");
  for (const [terrain, number, p] of s.tiles) {{
    line(number === null ? terrain + " (no number)" : terrain + " " + number + "  (" + p + (p === 1 ? " pip)" : " pips)"));
  }}
  line("Harbor: " + (s.harbor === null ? "none" : (s.harbor === "3:1" ? "3:1 any" : "2:1 " + s.harbor)));
  document.querySelectorAll(".spot.active").forEach(e => e.classList.remove("active"));
  g.classList.add("active");
  tip.hidden = false;
  const r = g.querySelector(".dot").getBoundingClientRect();
  const w = wrap.getBoundingClientRect();
  let left = r.right - w.left + 10;
  if (left + tip.offsetWidth > w.width) left = r.left - w.left - tip.offsetWidth - 10;
  tip.style.left = Math.max(0, left) + "px";
  tip.style.top = Math.max(0, r.top - w.top - 10) + "px";
}}
function hide(g) {{
  g.classList.remove("active");
  tip.hidden = true;
}}
document.querySelectorAll(".spot").forEach(g => {{
  const hit = g.querySelector(".hit");
  hit.addEventListener("pointerenter", () => show(g));
  hit.addEventListener("pointerleave", () => hide(g));
  hit.addEventListener("focus", () => show(g));
  hit.addEventListener("blur", () => hide(g));
}});
</script>
</body></html>"""
