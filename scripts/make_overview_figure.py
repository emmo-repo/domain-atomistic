#!/usr/bin/env python
"""Generate figures/atomistic-overview.svg, the overview figure on the landing page.

The layout is curated by hand (see PANELS below) so that the figure stays
readable; update PANELS when classes are added to or removed from
atomistic.ttl, then re-run:

    python scripts/make_overview_figure.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

VERSION = "0.0.4"
EMMO_VERSION = "1.0.4"
OUT = Path(__file__).resolve().parent.parent / "figures" / "atomistic-overview.svg"

# Each panel: title, accent colour, and a list of (EMMO parent, tree).
# A tree node is (label, children, extras) where extras is a dict with
# optional keys "individuals" (list), "note" (str).
N = lambda label, *children, **extras: (label, list(children), extras)  # noqa: E731

PANELS = [
    ("Atomistic computation models", "#2f6fb0", [
        ("MathematicalModel", [
            N("AtomisticComputationModel",
              N("AtomisticSystemModel",
                N("BulkModel"), N("SurfaceModel"), N("GasPhaseModel")),
              N("Functional", individuals=["PBE", "RPBE", "B3LYP", "r2SCAN", "BEEF-vdW"]),
              N("BasisSet", individuals=["aug-cc-pVDZ"]),
              N("SolvationModel", individuals=["COSMO"]),
              N("SolvationModelSolvent")),
        ]),
    ]),
    ("Quantum-mechanical theory", "#7b4fa6", [
        ("ElectronicModel", [N("DensityFunctionalTheory", note="DFT")]),
        ("PhysicsEquation", [
            N("SchrodingerEquation",
              N("TimeDependentSchrodingerEquation"),
              N("TimeIndependentSchrodingerEquation",
                N("KohnShamEquation")),
              note="has Hamiltonian, WaveFunction"),
        ]),
        ("MathematicalOperator", [N("PhysicalOperator", N("Hamiltonian", note="hasEigenvalue some Energy"))]),
        ("ISQDimensionlessQuantity", [N("WaveFunction")]),
    ]),
    ("Computations", "#c0561b", [
        ("PhysicsMathematicalComputation", [
            N("ElectronicComputation",
              N("DFTComputation"),
              N("NWChemComputation",
                N("NWChemDFTModuleCOSMO"),
                N("NWChemFiniteDifferenceHessian"),
                N("NWChemGeometryOptimization"))),
            N("GeometryOptimization"),
        ]),
    ]),
    ("Potential energy surface", "#1f8a70", [
        ("TwoManifold", [N("PotentialEnergySurface", note="PES")]),
        ("Point", [
            N("StationaryPoint",
              N("Minimum"),
              N("SaddlePoint"),
              N("PESStationaryPoint",
                N("PESMinimum"), N("PESSaddlePoint"),
                note="isPartOf some PES")),
        ]),
    ]),
    ("Simulation software", "#a0346b", [
        ("PhysicalBasedSimulationSoftware", [
            N("AtomisticSimulationSoftware",
              N("DFTSimulationSoftware", note="e.g. VASP, NWChem"),
              N("ForceFieldSimulationSoftware", note="e.g. LAMMPS")),
        ]),
    ]),
    ("Electronic states and properties", "#5b6b2f", [
        ("TemporalTile", [N("ElectronicState", N("GroundState"))]),
    ]),
]

# Additional superclasses (multiple inheritance), drawn as dashed arrows
# from child to parent within the same panel.
EXTRA_PARENTS = [
    ("NWChemGeometryOptimization", "GeometryOptimization"),
    ("PESMinimum", "Minimum"),
    ("PESSaddlePoint", "SaddlePoint"),
]

PROPERTIES = [
    ("hasSpecies", "Material → MolecularEntity"),
    ("hasEigenvalue", "MathematicalOperator → e.g. Energy"),
    ("hasNumberOfAtoms", "MolecularEntity → xsd:int"),
]

# ---------------------------------------------------------------- layout
FONT = "Helvetica, Arial, sans-serif"
CW = 7.1          # approx. character width at 12.5px
CWB = 7.75        # approx. bold character width at 12.5px
ROW = 26          # vertical pitch of a class row
INDENT = 22
PAD = 16
COL_W = 410
GAP = 22
HEAD = 92         # height of the title band
INK = "#1f2933"
MUTED = "#6b7682"


def tw(text, cw=CW):
    """Rough text width: capitals and wide glyphs count ~1.25 normal ones."""
    return sum(cw * (1.18 if ch.isupper() or ch in "mw" else 1.0) for ch in text)


BOXES = {}  # label -> (x, y, w, h, accent), filled in while drawing
EXTENTS = []  # (x_right, y_top, y_bottom) of every drawn box and note


class Canvas:
    def __init__(self):
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=12.5, fill=INK, weight="normal", style="normal", anchor="start"):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
                 f'font-weight="{weight}" font-style="{style}" text-anchor="{anchor}">{escape(s)}</text>')


def lighten(hex_colour, f):
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def draw_tree(c, node, x, y, accent, depth=0):
    """Draw node at (x, y) (top-left of its row). Returns the next free y."""
    label, children, extras = node
    w = tw(label, CWB) + 18
    h = 20
    c.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="4" '
          f'fill="{lighten(accent, 0.86)}" stroke="{accent}" stroke-width="1.2"/>')
    c.text(x + 9, y + 14.2, label, fill=INK, weight="600")
    BOXES[label] = (x, y, w, h, accent)
    EXTENTS.append((x + w, y, y + h))
    nx = x + w + 8
    if "note" in extras:
        c.text(nx, y + 14, extras["note"], size=11, fill=MUTED, style="italic")
        EXTENTS.append((nx + tw(extras["note"], 6.2), y, y + h))
    ny = y + ROW
    if extras.get("individuals"):
        ix = x + INDENT
        c.add(f'<path d="M{x + 10:.1f},{y + h:.1f} V{ny + 9:.1f} H{ix:.1f}" fill="none" '
              f'stroke="{accent}" stroke-width="1" stroke-dasharray="2 2"/>')
        for ind in extras["individuals"]:
            iw = tw(ind, 6.9) + 14
            c.add(f'<rect x="{ix:.1f}" y="{ny:.1f}" width="{iw:.1f}" height="18" rx="9" '
                  f'fill="#ffffff" stroke="{accent}" stroke-width="1" stroke-dasharray="3 2"/>')
            c.text(ix + 7, ny + 12.8, ind, size=11, fill=accent)
            ix += iw + 5
        ny += ROW - 2
    for child in children:
        cx = x + INDENT
        child_y = ny
        c.add(f'<path d="M{x + 10:.1f},{y + h:.1f} V{child_y + 10:.1f} H{cx:.1f}" fill="none" '
              f'stroke="{accent}" stroke-width="1.2"/>')
        ny = draw_tree(c, child, cx, child_y, accent, depth + 1)
    return ny


def tree_height(node):
    label, children, extras = node
    h = ROW + (ROW - 2 if extras.get("individuals") else 0)
    return h + sum(tree_height(ch) for ch in children)


def panel_height(groups, extra=0):
    h = 44
    for parent, trees in groups:
        h += 24 + sum(tree_height(t) for t in trees) + 6
    return h + extra + PAD - 6


def draw_panel(c, x, y, w, h, title, accent, groups, properties=None):
    c.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#ffffff" '
          f'stroke="{lighten(accent, 0.55)}" stroke-width="1.2"/>')
    c.add(f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{accent}"/>')
    c.text(x + PAD + 4, y + 27, title, size=15.5, fill=accent, weight="700")
    cy = y + 44
    for parent, trees in groups:
        label = f"emmo:{parent}"
        pw = tw(label, 6.6) + 16
        px = x + PAD + 4
        c.add(f'<rect x="{px}" y="{cy}" width="{pw:.1f}" height="18" rx="9" fill="#eef1f4" '
              f'stroke="#b8c0c8" stroke-dasharray="4 2"/>')
        c.text(px + 8, cy + 12.8, label, size=11.5, fill=MUTED)
        ty = cy + 24
        for t in trees:
            c.add(f'<path d="M{px + 12},{cy + 18} V{ty + 10} H{px + 22}" fill="none" '
                  f'stroke="#b8c0c8" stroke-width="1.2" stroke-dasharray="4 2"/>')
            ty = draw_tree(c, t, px + 22, ty, accent)
        cy = ty + 6
    if properties:
        cy += 4
        c.text(x + PAD + 4, cy + 10, "Relations", size=12.5, fill=accent, weight="700")
        cy += 20
        for name, sig in properties:
            c.add(f'<rect x="{x + PAD + 4}" y="{cy}" width="{tw(name, CWB) + 14:.1f}" height="19" rx="3" '
                  f'fill="#ffffff" stroke="{accent}"/>')
            c.text(x + PAD + 11, cy + 13.6, name, weight="600")
            c.text(x + PAD + 4 + tw(name, CWB) + 22, cy + 13.6, sig, size=11.5, fill=MUTED)
            cy += 25


def main():
    c = Canvas()
    width = 3 * COL_W + 4 * GAP
    # two rows of three panels; heights equalised per row
    props_extra = 24 + 25 * len(PROPERTIES)
    heights = [panel_height(g, props_extra if i == 5 else 0) for i, (_, _, g) in enumerate(PANELS)]
    row_h = [max(heights[:3]), max(heights[3:])]
    legend_h = 40
    height = HEAD + row_h[0] + GAP + row_h[1] + GAP + legend_h

    # title band
    c.add(f'<rect width="{width}" height="{height}" fill="#f7f8fa"/>')
    c.text(GAP, 42, "Atomistic Domain Ontology", size=26, fill=INK, weight="700")
    c.text(GAP, 68, "An EMMO-based domain ontology for atomistic and electronic modelling",
           size=14, fill=MUTED)
    badge = f"v{VERSION}  ·  EMMO {EMMO_VERSION}"
    bw = tw(badge, 7.6) + 24
    c.add(f'<rect x="{width - GAP - bw:.1f}" y="26" width="{bw:.1f}" height="28" rx="14" fill="{INK}"/>')
    c.text(width - GAP - bw / 2, 45, badge, size=13, fill="#ffffff", weight="600", anchor="middle")

    for i, (title, accent, groups) in enumerate(PANELS):
        row, col = divmod(i, 3)
        x = GAP + col * (COL_W + GAP)
        y = HEAD + row * (row_h[0] + GAP)
        draw_panel(c, x, y, COL_W, row_h[row], title, accent, groups,
                   PROPERTIES if i == 5 else None)

    # multiple-inheritance arrows
    c.add('<defs>' + "".join(
        f'<marker id="arr{a[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{a}"/></marker>'
        for a in {acc for _, acc, _ in PANELS}) + '</defs>')
    for i, (child, parent) in enumerate(EXTRA_PARENTS):
        x1, y1, w1, h1, acc = BOXES[child]
        x2, y2, w2, h2, _ = BOXES[parent]
        sx, sy = x1 + w1, y1 + h1 / 2
        ex, ey = x2 + w2 + 2, y2 + h2 / 2
        lo, hi = min(y1, y2), max(y1, y2) + h1
        clear = max(xr for xr, t, b in EXTENTS if b >= lo and t <= hi and xr < x1 + COL_W)
        bend = clear + 14 + 16 * i
        r = 6 if ey < sy else -6  # rounded corners of an orthogonal route
        c.add(f'<path d="M{sx:.1f},{sy:.1f} H{bend - 6:.1f} Q{bend:.1f},{sy:.1f} {bend:.1f},{sy - r:.1f} '
              f'V{ey + r:.1f} Q{bend:.1f},{ey:.1f} {bend - 6:.1f},{ey:.1f} H{ex:.1f}" '
              f'fill="none" stroke="{acc}" stroke-width="1.2" stroke-dasharray="5 3" '
              f'marker-end="url(#arr{acc[1:]})"/>')

    # legend
    ly = HEAD + row_h[0] + GAP + row_h[1] + GAP + 6
    lx = GAP
    c.add(f'<rect x="{lx}" y="{ly}" width="118" height="18" rx="9" fill="#eef1f4" stroke="#b8c0c8" stroke-dasharray="4 2"/>')
    c.text(lx + 8, ly + 12.8, "emmo:Parent", size=11.5, fill=MUTED)
    c.text(lx + 128, ly + 13, "class in EMMO", size=12, fill=MUTED)
    lx += 250
    c.add(f'<rect x="{lx}" y="{ly}" width="74" height="20" rx="4" fill="#e8eef6" stroke="#2f6fb0" stroke-width="1.2"/>')
    c.text(lx + 9, ly + 14.2, "Class", weight="600")
    c.text(lx + 84, ly + 14, "class in this ontology (lines = subclass of)", size=12, fill=MUTED)
    lx += 380
    c.add(f'<rect x="{lx}" y="{ly + 1}" width="56" height="18" rx="9" fill="#fff" stroke="#2f6fb0" stroke-dasharray="3 2"/>')
    c.text(lx + 7, ly + 13.8, "PBE", size=11, fill="#2f6fb0")
    c.text(lx + 66, ly + 14, "named individual", size=12, fill=MUTED)
    lx += 190
    c.add(f'<path d="M{lx},{ly + 10} H{lx + 40}" stroke="{MUTED}" stroke-width="1.2" '
          f'stroke-dasharray="5 3" marker-end="url(#arr2f6fb0)"/>')
    c.text(lx + 50, ly + 14, "additional superclass", size=12, fill=MUTED)
    lx += 210
    c.text(lx, ly + 14, "italic = note / restriction", size=12, fill=MUTED, style="italic")

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height:.0f}" '
           f'viewBox="0 0 {width} {height:.0f}" font-family="{FONT}">\n'
           f'<title>Overview of the Atomistic Domain Ontology v{VERSION}</title>\n'
           + "\n".join(c.parts) + "\n</svg>\n")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
