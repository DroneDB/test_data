#!/usr/bin/env python3
"""Writes the synthetic CAD test drawings of this folder, deterministically.

Files written (next to this script):

  floor_plan_m.dxf          ASCII DXF R2000, $INSUNITS 6 (metres), extent x 0..50, y 0..40, all Z = 0,
                            code page ANSI_1252 (the file bytes are Windows-1252, not valid UTF-8)
  floor_plan_m_binary.dxf   small binary DXF in metres, same family of content, extent inside +-180/+-90
  cube.prj                  local (engineering) CRS sidecar for the existing cube.dxf
  utm32n_site_styled.dxf    utm32n_site.dxf plus styled entities (red line, green hatch, ACI 7 line,
  utm32n_site_styled.prj    overlapping texts, a text on a web-map tile edge); .prj copied from utm32n_site.prj

Run (ezdxf is NOT a project dependency; install it into a throwaway virtual environment):

  python3 -m venv /tmp/cad-venv
  /tmp/cad-venv/bin/pip install ezdxf pyproj      # pyproj is optional, it only re-checks the tile edge
  /tmp/cad-venv/bin/python make_cad_test_drawings.py

Written with ezdxf 1.4.5 and pyproj 3.8.0. Running it twice gives byte-identical files (the time stamps
and the GUIDs of the header are fixed with an ezdxf option).

Notes:
  * A layer named "<img src=x onerror=alert(1)>" cannot be written: DXF forbids < > / \\ " : ; ? * | = in
    names and ezdxf refuses them, so the floor plan has no such layer.
  * The only non-ASCII text is "Citta" with a grave accent in floor_plan_m.dxf. ezdxf encodes it as
    Windows-1252 (byte 0xE0) because $DWGCODEPAGE is ANSI_1252. The script checks that.
"""

import shutil
import sys
from pathlib import Path

import ezdxf
from ezdxf import bbox
from ezdxf.enums import TextEntityAlignment

HERE = Path(__file__).resolve().parent

# ezdxf would write the time of the run and random GUIDs: this option fixes them (the option is
# process-wide and is not saved to the ezdxf configuration file).
ezdxf.options.write_fixed_meta_data_for_testing = True

# The accented word of the code page check, written with an escape so that this file stays ASCII.
CITTA = "Città"


def new_doc(units=6):
    doc = ezdxf.new("R2000", setup=True)
    doc.units = units  # $INSUNITS
    return doc


def set_extents(doc):
    """$EXTMIN and $EXTMAX from the drawn entities, as a CAD program would write them.

    ezdxf rewrites them on save from the layout and skips a minimum at the origin (a zero vector is
    falsy there), so its method is replaced for this document.
    """
    box = bbox.extents(doc.modelspace(), fast=False)

    def update_extents():
        doc.header["$EXTMIN"] = tuple(box.extmin)
        doc.header["$EXTMAX"] = tuple(box.extmax)

    doc.update_extents = update_extents
    return box


def layer(doc, name, aci):
    return doc.layers.add(name, color=aci)


def rect(msp, x0, y0, x1, y1, layer_name):
    return msp.add_lwpolyline(
        [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
        close=True,
        dxfattribs={"layer": layer_name, "elevation": 0.0},
    )


def solid_hatch(msp, points, layer_name, aci=256):
    """aci 256 = BYLAYER (ezdxf would write ACI 7 otherwise)."""
    hatch = msp.add_hatch(color=aci, dxfattribs={"layer": layer_name})  # solid fill by default
    hatch.paths.add_polyline_path(points, is_closed=True)
    return hatch


def add_desk_block(doc):
    block = doc.blocks.new("DESK")
    block.add_lwpolyline([(0, 0), (2, 0), (2, 1), (0, 1)], close=True)
    block.add_circle((1, 0.5), 0.25)
    block.add_line((0, 0), (2, 1))
    return block


def make_floor_plan(path):
    doc = new_doc()
    msp = doc.modelspace()

    layer(doc, "WALLS", 7)          # white on a dark background, black on a light one
    layer(doc, "DOORS", 1)          # red
    layer(doc, "ROOMS", 3)          # green
    layer(doc, "COLUMNS", 5)        # blue
    layer(doc, "FURNITURE", 4)      # cyan
    layer(doc, "FLOOR-FILL", 30)    # orange
    layer(doc, "DIMENSIONS", 2)     # yellow
    layer(doc, "TEXT-ROOMS", 3)
    layer(doc, "TEXT-AREAS", 6)     # magenta
    layer(doc, "TEXT-NOTES", 7)

    # Outer walls, one closed rectangle of four lines (50 x 40 m).
    for p, q in [((0, 0), (50, 0)), ((50, 0), (50, 40)), ((50, 40), (0, 40)), ((0, 40), (0, 0))]:
        msp.add_line(p + (0,), q + (0,), dxfattribs={"layer": "WALLS"})
    # Interior wall of exactly 11.43 m with clean end points, alone on its line (nothing else touches it).
    msp.add_line((10, 20, 0), (21.43, 20, 0), dxfattribs={"layer": "WALLS"})
    # A second partition, for the snap and layer tests.
    msp.add_line((30, 0, 0), (30, 25, 0), dxfattribs={"layer": "WALLS"})

    # 10 x 8 rectangle: area 80, perimeter 36.
    rect(msp, 36, 28, 46, 36, "ROOMS")

    # Door: leaf line and swing arc (red).
    msp.add_line((30, 25, 0), (33, 25, 0), dxfattribs={"layer": "DOORS"})
    msp.add_arc((30, 25), radius=3, start_angle=0, end_angle=90, dxfattribs={"layer": "DOORS"})
    # Column.
    msp.add_circle((25, 10), radius=1, dxfattribs={"layer": "COLUMNS"})

    # Two SOLID-fill hatches: the entity colour of the second overrides its layer.
    solid_hatch(msp, [(2, 2), (9, 2), (9, 9), (2, 9)], "FLOOR-FILL")
    solid_hatch(msp, [(12, 2), (20, 2), (20, 8), (16, 11), (12, 8)], "FLOOR-FILL", aci=5)

    # Block INSERT.
    add_desk_block(doc)
    msp.add_blockref("DESK", (40, 10), dxfattribs={"layer": "FURNITURE"})

    # Texts.
    text_attribs = {"layer": "TEXT-ROOMS", "height": 1.0}
    msp.add_text("U1", dxfattribs=dict(text_attribs)).set_placement((12, 30))
    msp.add_text(CITTA, dxfattribs=dict(text_attribs)).set_placement((32, 5))
    rotated = msp.add_text("Rotated 30", dxfattribs=dict(text_attribs, rotation=30))
    rotated.set_placement((3, 30))
    for i, (txt, pos) in enumerate([("A1 80 m2", (37, 31)), ("A2 36 m", (37, 29)), ("A3 11.43 m", (12, 22))]):
        msp.add_text(txt, dxfattribs={"layer": "TEXT-AREAS", "height": 0.8}).set_placement(pos)

    # MTEXT with two lines.
    msp.add_mtext(
        "Office\\PMeeting room",
        dxfattribs={"layer": "TEXT-NOTES", "char_height": 1.0, "insert": (22, 34), "width": 10},
    )

    # One linear DIMENSION of the 11.43 m wall, rendered to its anonymous block.
    dim = msp.add_linear_dim(
        base=(15, 24),
        p1=(10, 20),
        p2=(21.43, 20),
        dimstyle="EZDXF",
        # the EZDXF style measures in centimetres (linear factor 100, no decimals): show 11.43 in metres
        override={"dimlfac": 1.0, "dimdec": 2, "dimtxt": 0.6, "dimasz": 0.4, "dimexe": 0.2, "dimexo": 0.2},
        dxfattribs={"layer": "DIMENSIONS"},
    )
    dim.render()

    set_extents(doc)
    doc.saveas(path)


def make_binary_floor_plan(path):
    doc = new_doc()
    msp = doc.modelspace()
    layer(doc, "WALLS", 7)
    layer(doc, "ROOMS", 3)
    layer(doc, "TEXT-AREAS", 6)
    for p, q in [((0, 0), (20, 0)), ((20, 0), (20, 10)), ((20, 10), (0, 10)), ((0, 10), (0, 0))]:
        msp.add_line(p + (0,), q + (0,), dxfattribs={"layer": "WALLS"})
    msp.add_line((5, 5, 0), (16.43, 5, 0), dxfattribs={"layer": "WALLS"})
    rect(msp, 12, 1, 16, 4, "ROOMS")
    msp.add_text("U1", dxfattribs={"layer": "TEXT-AREAS", "height": 0.8}).set_placement((2, 7))
    set_extents(doc)
    doc.saveas(path, fmt="bin")


# --- utm32n_site_styled ------------------------------------------------------------------------------

# A vertical web-map tile edge at zoom 18 (EPSG:3857, tile side 2 * 20037508.342789244 / 2**18 =
# 152.874 m) crossing the site: tile column 137758 starts at X = -20037508.342789244 + 137758 * side
# = 1022115.94 m, which is E 514215.18, N 5034149.92 in EPSG:32632 (from pyproj, EPSG:3857 -> 32632).
# The edge is almost, not exactly, a north-south line in UTM (0.03 m of easting per 14 m of
# northing), so a label of 2 m height and about 14 m width centred on that point straddles it.
TILE_EDGE_EASTING = 514215.18
TILE_EDGE_NORTHING = 5034149.92
TILE_ZOOM = 18


def check_tile_edge():
    """With pyproj at hand: the label point is on a zoom 18 tile edge (within a centimetre). Returns True if checked."""
    try:
        from pyproj import Transformer
    except ImportError:
        return False
    to_3857 = Transformer.from_crs(32632, 3857, always_xy=True)
    side = 2 * 20037508.342789244 / 2 ** TILE_ZOOM
    x, _ = to_3857.transform(TILE_EDGE_EASTING, TILE_EDGE_NORTHING)
    column = (x + 20037508.342789244) / side
    if abs(column - round(column)) * side > 0.01:
        sys.exit(f"the label point is {abs(column - round(column)) * side:.3f} m from a tile edge")
    return True


def make_utm_styled(src, dst_dxf, dst_prj, src_prj):
    doc = ezdxf.readfile(src)
    doc.units = 6
    msp = doc.modelspace()

    layer(doc, "STYLE-RED", 1)
    layer(doc, "STYLE-GREEN", 3)
    layer(doc, "STYLE-WHITE", 7)
    layer(doc, "STYLE-TEXT", 2)

    # Red line (ACI 1), ACI 7 line, green solid hatch (ACI 3).
    msp.add_line((514050, 5034400, 0), (514200, 5034450, 0), dxfattribs={"layer": "STYLE-RED"})
    msp.add_line((514050, 5034350, 0), (514200, 5034350, 0), dxfattribs={"layer": "STYLE-WHITE"})
    solid_hatch(msp, [(514300, 5034050), (514400, 5034050), (514400, 5034150), (514300, 5034150)], "STYLE-GREEN")

    # Two overlapping texts, about 2 drawing units high (the second is 1.5 m right and 0.5 m up).
    for txt, pos in [("Overlap A", (514300, 5034300)), ("Overlap B", (514301.5, 5034300.5))]:
        t = msp.add_text(txt, dxfattribs={"layer": "STYLE-TEXT", "height": 2.0})
        t.set_placement(pos)

    # A text centred on a zoom 18 tile edge, so that it is cut by two tiles.
    t = msp.add_text("TILE EDGE", dxfattribs={"layer": "STYLE-TEXT", "height": 2.0})
    t.set_placement((TILE_EDGE_EASTING, TILE_EDGE_NORTHING), align=TextEntityAlignment.MIDDLE_CENTER)

    doc.saveas(dst_dxf)
    shutil.copyfile(src_prj, dst_prj)


def verify_codepage(path):
    data = Path(path).read_bytes()
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    else:
        sys.exit(f"{path} is valid UTF-8, expected Windows-1252")
    if CITTA not in data.decode("cp1252"):
        sys.exit(f"{path} has no Windows-1252 'Citta' text")
    if b"ANSI_1252" not in data:
        sys.exit(f"{path} has no ANSI_1252 code page")


def main():
    make_floor_plan(HERE / "floor_plan_m.dxf")
    verify_codepage(HERE / "floor_plan_m.dxf")
    make_binary_floor_plan(HERE / "floor_plan_m_binary.dxf")
    # cube.dxf is 3D (Z 0 and 1) and has no CRS: this sidecar makes it local on purpose, like
    # small_drawing_local.prj (no trailing newline there).
    (HERE / "cube.prj").write_bytes(b'LOCAL_CS["Drawing",UNIT["metre",1]]')
    make_utm_styled(
        HERE / "utm32n_site.dxf",
        HERE / "utm32n_site_styled.dxf",
        HERE / "utm32n_site_styled.prj",
        HERE / "utm32n_site.prj",
    )
    print("tile edge checked with pyproj" if check_tile_edge() else "pyproj missing: tile edge not re-checked")


if __name__ == "__main__":
    main()
