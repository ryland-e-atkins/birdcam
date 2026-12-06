"""All-in-one bird camera enclosure: Raspberry Pi 4 + camera + window hood.

Four printed parts, all printable without supports:
  shell.stl   top + walls. The camera board screws to two ribs behind the
              front wall. Print it upside down (top plate on the bed).
  base.stl    bottom plate. The Pi screws onto its standoffs.
  hood_*.stl  one per lens (60, 20 or 10 degrees); screws onto the front
              around the lens and rests on the glass
              (a foam ring on its rim blocks reflections from the room).
              Print it standing on its rim.
  mount.stl   GoPro-style 2-prong plate that screws under the base, so the
              whole unit goes on a GoPro suction-cup mount (window) or a
              GoPro tabletop stand (sill). Print it plate down.

Assembly: camera onto the shell ribs, Pi onto the base, short ribbon cable
between them, lower the shell onto the base, screw together from below.

MEASURE YOUR CAMERA BOARD and set the CAM_* values before printing.
Run:  pip install manifold3d trimesh && python make_housing.py
Units: mm.  Axes: x = across, y = up, z = viewing direction (toward the glass).
The front wall's inner face is z = 0; the inside of the box is at z < 0.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold

# ---- measure these on your camera board -----------------------------------
CAM_HOLE_DX = 29.0      # mounting hole spacing, left-right (centre to centre)
CAM_HOLE_DY = 29.0      # mounting hole spacing, top-bottom
CAM_HOLDER_H = 11.0     # board surface to the front face of the lens holder / IR-cut module
LENS_CLEAR_D = 22.0     # hole for the M12 lens barrel (telephoto barrels run up to ~20 mm), with room to turn it
# Day/night light sensor window, (x, y) in mm from the lens centre, or None.
# Needed if the sensor sits on the FRONT of the main board: inside a closed
# box it would think it's always night and daytime colours turn pink.
# Keep it within ~13 mm of the centre so it looks out through the hood.
LDR_HOLE: tuple[float, float] | None = None

# ---- Raspberry Pi 4 (official mechanical drawing) ---------------------------
PI_L, PI_W = 85.0, 56.0
PI_HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]  # from the SD-card end, power edge
PI_USBC_X = 11.2            # USB-C centre along the board from the SD end
PI_STANDOFF = 5.0           # board bottom above the base plate

# ---- box ------------------------------------------------------------------------
WALL = 2.4
FRONT_WALL = 4.0            # thicker, so the hood screws bite
IN_W, IN_H = 70.0, 48.0     # inside width / height
CAM_ZONE = 20.0             # front wall to the back of the camera board + connector
PI_BACK_GAP = 2.5           # room behind the SD-card end
IN_D = CAM_ZONE + 2.0 + PI_L + PI_BACK_GAP   # 2.0 = USB/Ethernet overhang past the board
LENS_Y = 25.5               # lens centre height above the base plate (hood flange clears the bottom)
PILOT_M25 = 2.2             # self-tapping M2.5 pilot
CLEAR_M25 = 2.9
PILOT_M2 = 1.8

# Pi placement: SD-card end at the back, ports along the -x wall
PI_Z0 = -IN_D + PI_BACK_GAP          # z of the SD-card end of the board
PI_X0 = -IN_W / 2 + 5.5              # x of the power-port edge of the board (clear of the corner bosses)

# ---- hood ------------------------------------------------------------------------
HOOD_ID, HOOD_LEN, RIM_OD = 30.0, 30.0, 50.0
# One hood per lens in the Arducam 10-lens kit. Longer hoods block more room
# reflections, but a wide lens sees the inside of a long hood (dark corners),
# so each hood is as long as its lens allows: tube length in mm.
HOODS = {"hood_60deg": 2.0,    # feeder under 5 ft away
         "hood_20deg": 18.0,   # about 10 ft
         "hood_10deg": 30.0}   # about 20 ft
HOOD_SCREW_R = 21.0
HOOD_SCREW_ANGLES = (90, 210, 330)

# ---- GoPro 2-prong interface ------------------------------------------------------
PRONG_T, PRONG_GAP, PRONG_R, PRONG_LEN, PRONG_HOLE = 3.0, 3.2, 7.5, 15.7, 5.3
MOUNT_BOSSES = [(sx * (IN_W / 2 - 3.5), z) for sx in (-1, 1) for z in (-40.0, -75.0)]

# Softened outside edges: rounded vertical corners, 45-degree chamfers on the
# top and bottom edges (chamfers print cleanly on the bed and as overhangs).
CORNER_R = 3.5
EDGE_CHAMFER = 1.0

SEG = 64
OUT_W, OUT_D = IN_W + 2 * WALL, IN_D + WALL + FRONT_WALL


def box(w, h, d, x=0.0, y=0.0, z=0.0):
    """Box from (x-w/2, y, z) to (x+w/2, y+h, z+d)."""
    return Manifold.cube([w, h, d]).translate([x - w / 2, y, z])


def cyl_y(d, h, x, z, y=0.0):
    """Vertical cylinder (along y) standing at (x, z) from height y."""
    return Manifold.cylinder(h, d / 2, d / 2, SEG).rotate([-90, 0, 0]).translate([x, y, z])


def cyl_z(d, length, x=0.0, y=0.0, z=0.0):
    return Manifold.cylinder(length, d / 2, d / 2, SEG).translate([x, y, z])


def rounded_block(w, h, d, r=CORNER_R, c=EDGE_CHAMFER, y=0.0, zc=0.0, chamfer_top=True, chamfer_bottom=True):
    """Block w (x) by h (y) by d (z), centred on x=0 and z=zc, from height y.
    Vertical edges rounded with radius r; top/bottom outside edges chamfered by c."""
    full = CrossSection.square([w - 2 * r, d - 2 * r], center=True).offset(r, JoinType.Round, circular_segments=SEG)
    inset = CrossSection.square([w - 2 * r, d - 2 * r], center=True).offset(r - c, JoinType.Round, circular_segments=SEG)
    lo = c if chamfer_bottom else 0.0
    hi = c if chamfer_top else 0.0
    core = Manifold.extrude(full, h - lo - hi).translate([0, 0, lo])
    parts = [core]
    if chamfer_bottom:
        parts.append(Manifold.extrude(inset, h - hi))
    if chamfer_top:
        parts.append(Manifold.extrude(inset, h - lo).translate([0, 0, lo]))
    blk = Manifold.batch_hull(parts)
    return blk.rotate([-90, 0, 0]).translate([0, y, zc])


def chamfered_disc(d, h, c=0.8, z=0.0, top=True, bottom=True):
    """Cylinder along z with its outside circular edges chamfered."""
    parts = [Manifold.cylinder(h - (c if top else 0) - (c if bottom else 0), d / 2, d / 2, SEG).translate([0, 0, c if bottom else 0])]
    parts.append(Manifold.cylinder(h - (c if top else 0), d / 2 - c, d / 2 - c, SEG) if bottom else Manifold())
    if top:
        parts.append(Manifold.cylinder(h - (c if bottom else 0), d / 2 - c, d / 2 - c, SEG).translate([0, 0, c if bottom else 0]))
    return Manifold.batch_hull([p for p in parts if not p.is_empty()]).translate([0, 0, z])


def corner_positions():
    # Boss centres 2 mm from the inner walls, so each 6 mm boss sinks 1 mm into
    # the walls and fuses with them (a boss merely touching a wall is fragile).
    bx = IN_W / 2 - 2.0
    return [(sx * bx, z) for sx in (-1, 1) for z in (-2.0, -IN_D + 2.0)]


def pi_hole_xz():
    return [(PI_X0 + hy, PI_Z0 + hx) for hx, hy in PI_HOLES]


def shell() -> Manifold:
    """In use: walls from y=0 (resting on the base) up to the top plate."""
    outer = rounded_block(OUT_W, IN_H + WALL, OUT_D, zc=(FRONT_WALL - IN_D - WALL) / 2)
    cavity = box(IN_W, IN_H + 0.01, IN_D, y=-0.01, z=-IN_D)
    s = outer - cavity
    # lens hole + optional light-sensor window
    s -= cyl_z(LENS_CLEAR_D, FRONT_WALL + 2, y=LENS_Y, z=-1)
    if LDR_HOLE:
        s -= cyl_z(5.0, FRONT_WALL + 2, LDR_HOLE[0], LENS_Y + LDR_HOLE[1], -1)
    # hood screw pilots in the front wall
    for a in HOOD_SCREW_ANGLES:
        x, y = HOOD_SCREW_R * np.cos(np.radians(a)), LENS_Y + HOOD_SCREW_R * np.sin(np.radians(a))
        s -= cyl_z(PILOT_M25, FRONT_WALL + 2, x, y, -1)   # M2.5 x 6 through the hood flange
    # camera ribs: vertical strips behind the front wall, the board screws to their back faces
    rib_lo = LENS_Y - CAM_HOLE_DY / 2 - 6
    for sx in (-1, 1):
        x = sx * CAM_HOLE_DX / 2
        s += box(6.0, IN_H - rib_lo + 0.5, CAM_HOLDER_H + 0.5, x=x, y=rib_lo, z=-CAM_HOLDER_H)
        for sy in (-1, 1):
            s -= cyl_z(PILOT_M2, 8.0, x, LENS_Y + sy * CAM_HOLE_DY / 2, -CAM_HOLDER_H - 0.01)
    # corner screw bosses (screws come up through the base)
    for x, z in corner_positions():
        s += cyl_y(6.0, IN_H + 0.5, x, z)
        s -= cyl_y(PILOT_M25, 10.0, x, z, -0.01)
    # USB-C power notch in the -x wall, open at the bottom edge
    usbc_z = PI_Z0 + PI_USBC_X
    s -= box(WALL + 4, 15.0, 14.0, x=-OUT_W / 2, y=-0.01, z=usbc_z - 7.0)
    # SD-card notch in the back wall
    sd_x = PI_X0 + PI_W / 2
    s -= box(15.0, 6.0, WALL + 4, x=sd_x, y=-0.01, z=-IN_D - WALL - 2)
    # vents: slots in both side walls (upper half) and the top plate over the Pi
    for z in np.arange(PI_Z0 + 10, PI_Z0 + PI_L - 5, 9.0):
        s -= box(OUT_W + 2, 14.0, 3.0, y=IN_H - 20.0, z=z)
    for z in np.arange(PI_Z0 + 12, PI_Z0 + PI_L - 8, 8.0):
        s -= box(IN_W - 24.0, WALL + 2, 3.0, y=IN_H - 1, z=z)
    return s


def base() -> Manifold:
    """In use: plate from y=-WALL to y=0, standoffs up."""
    b = rounded_block(OUT_W, WALL, OUT_D, c=0.8, y=-WALL, zc=(FRONT_WALL - IN_D - WALL) / 2, chamfer_top=False)
    for x, z in pi_hole_xz():
        b += cyl_y(6.0, PI_STANDOFF + 0.5, x, z, -0.5)
        b -= cyl_y(PILOT_M25, PI_STANDOFF + 0.02, x, z, -0.01)   # M2.5 x 6 through the Pi
    for x, z in corner_positions():
        b -= cyl_y(CLEAR_M25, WALL + 2, x, z, -WALL - 1)
    for x, z in MOUNT_BOSSES:  # mount plate screws up into these; low enough to pass under the Pi's edge
        b += cyl_y(6.0, 4.5, x, z, -0.5)
        b -= cyl_y(PILOT_M25, 5.5, x, z, -WALL - 0.01)
    b -= front_arrow()
    return b


def front_arrow(depth: float = 0.8) -> Manifold:
    """Arrow engraved in the base's top face, in the empty camera end, pointing
    to the front. The Pi's USB/network ports face the arrow."""
    tip_z, head_z, tail_z = -3.0, -11.0, -18.0
    head = CrossSection([[(0.0, tip_z), (-7.0, head_z), (7.0, head_z)]])
    stem = CrossSection.square([4.0, head_z - tail_z + 0.5]).translate([-2.0, tail_z])
    shape = head + stem
    # CrossSection is in (x, z); extrude along y down from the top face
    # Rotating +90 about x maps (x, y, z) -> (x, -z, y): the outline's second axis
    # becomes z and the extrusion runs down into the plate from its top face (y=0).
    return Manifold.extrude(shape, depth + 0.01).rotate([90, 0, 0])


def hood(tube_len: float = HOOD_LEN) -> Manifold:
    """Printed rim-down: rim at z=0, tube up, a 45-degree skirt into the
    mounting flange at the top (no overhang steeper than 45 degrees)."""
    HOOD_LEN = tube_len  # noqa: N806 - shadows the default for this hood
    od = HOOD_ID + 2 * WALL
    tube = cyl_z(od, HOOD_LEN, z=0)
    rim = chamfered_disc(RIM_OD, WALL, top=False)
    flange_od = 2 * HOOD_SCREW_R + 9
    skirt_h = (flange_od - od) / 2
    skirt = Manifold.cylinder(skirt_h, od / 2, flange_od / 2, SEG).translate([0, 0, HOOD_LEN])
    flange = chamfered_disc(flange_od, WALL, z=HOOD_LEN + skirt_h, bottom=False)
    h = tube + rim + skirt + flange
    h -= cyl_z(HOOD_ID, HOOD_LEN + skirt_h + WALL + 2, z=-1)
    # widen the bore through the skirt so the lens barrel has room
    h -= Manifold.cylinder(skirt_h + WALL + 0.02, HOOD_ID / 2, HOOD_ID / 2 + 2, SEG).translate([0, 0, HOOD_LEN - 0.01])
    for a in HOOD_SCREW_ANGLES:
        x, y = HOOD_SCREW_R * np.cos(np.radians(a)), HOOD_SCREW_R * np.sin(np.radians(a))
        h -= cyl_z(CLEAR_M25, 40, x, y, HOOD_LEN - 5)
    return h


def mount() -> Manifold:
    """Printed plate-down, prongs up. Prong hole axis along x = tilt up/down."""
    xs = [x for x, _ in MOUNT_BOSSES]
    zs = [z for _, z in MOUNT_BOSSES]
    w, d = max(xs) - min(xs) + 12, max(zs) - min(zs) + 12
    plate = rounded_block(w, WALL + 0.6, d, r=4.0, c=0.8, chamfer_top=False).rotate([90, 0, 0])
    cz = (max(zs) + min(zs)) / 2
    for x, z in MOUNT_BOSSES:
        plate -= cyl_z(CLEAR_M25, 10, x, z - cz, -1)
    straight = PRONG_LEN - PRONG_R
    t = WALL + 0.6
    for sx in (-1, 1):
        x = sx * (PRONG_GAP / 2 + PRONG_T / 2)
        plate += Manifold.cube([PRONG_T, 2 * PRONG_R, straight + 0.5]).translate([x - PRONG_T / 2, -PRONG_R, t - 0.5])
        plate += Manifold.cylinder(PRONG_T, PRONG_R, PRONG_R, SEG).rotate([0, 90, 0]).translate([x - PRONG_T / 2, 0, t + straight])
    plate -= Manifold.cylinder(30, PRONG_HOLE / 2, PRONG_HOLE / 2, SEG).rotate([0, 90, 0]).translate([-15, 0, t + straight])
    return plate


# ---- print orientation ------------------------------------------------------------
def for_print_shell(s: Manifold) -> Manifold:
    """Top plate on the bed: flip upside down."""
    return s.rotate([180, 0, 0]).translate([0, IN_H + WALL, 0])


def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts))


# ---- tilt stand ------------------------------------------------------------------
STAND_PIVOT_H = 30.0        # sill to the hinge axis: room to tilt ~45 deg up, ~20 deg down
STAND_LEG_R = 60.0          # hub centre to the centre of each foot
STAND_FEET_DEG = (90 + 40, 90 - 40, 270)   # front feet spread forward: the hood makes it nose-heavy
NUT_FLATS = 8.4             # M5 nut is 8.0 mm across flats, plus clearance
NUT_DEPTH = 3.6


def tilt_stand() -> Manifold:
    """Three-legged stand with a GoPro-style 3-prong hinge on top.

    The mount plate's 2 prongs slot between these 3; the thumbscrew through the
    hinge sets the up/down angle. Printed as it stands (feet on the bed), z up.
    Hinge axis along x, so the camera tilts up and down.
    """
    hub = chamfered_disc(30.0, 6.0)
    legs = Manifold()
    for ang in STAND_FEET_DEG:  # two feet toward the window (+y), one back
        fx, fy = STAND_LEG_R * np.cos(np.radians(ang)), STAND_LEG_R * np.sin(np.radians(ang))
        legs += Manifold.batch_hull([chamfered_disc(14.0, 6.0), chamfered_disc(16.0, 6.0).translate([fx, fy, 0])])
    body = hub + legs
    pitch = PRONG_T + PRONG_GAP                 # finger centre spacing (6.2)
    straight = STAND_PIVOT_H - 6.0              # finger height above the hub to the hinge axis
    thick = 7.5                                 # the nut-side outer finger is thicker to hold the nut
    for i, x in enumerate((-pitch, 0.0, pitch)):
        t = thick if i == 2 else PRONG_T
        x0 = x - PRONG_T / 2                    # inner face position stays standard
        slab = Manifold.cube([t, 2 * PRONG_R, straight + 0.5]).translate([x0, -PRONG_R, 5.5])
        tip = Manifold.cylinder(t, PRONG_R, PRONG_R, SEG).rotate([0, 90, 0]).translate([x0, 0, STAND_PIVOT_H])
        body += slab + tip
    # fill the gaps between fingers low down, where the mating prongs never reach
    fill_top = STAND_PIVOT_H - PRONG_R - 1.5
    body += Manifold.cube([2 * pitch + PRONG_T, 2 * PRONG_R, fill_top - 5.5]).translate([-pitch - PRONG_T / 2, -PRONG_R, 5.5])
    # hinge hole and the M5 nut pocket (vertex up, so it prints without support)
    body -= Manifold.cylinder(40, PRONG_HOLE / 2, PRONG_HOLE / 2, SEG).rotate([0, 90, 0]).translate([-20, 0, STAND_PIVOT_H])
    nut_r = NUT_FLATS / np.sqrt(3)              # circumradius of the hex
    hexagon = CrossSection.circle(nut_r, 6).rotate(30)
    x_out = pitch - PRONG_T / 2 + thick
    pocket = Manifold.extrude(hexagon, NUT_DEPTH + 0.01).rotate([0, 90, 0]).translate([x_out - NUT_DEPTH, 0, STAND_PIVOT_H])
    return body - pocket


def export(m: Manifold, path: Path, y_up: bool = True) -> trimesh.Trimesh:
    """Write an STL with Z up for slicers (our 'up' is y)."""
    if y_up:
        m = m.rotate([90, 0, 0])
    tm = to_trimesh(m)
    tm.apply_translation([0, 0, -tm.bounds[0][2]])
    tm.export(path)
    return tm


if __name__ == "__main__":
    out = Path(__file__).parent
    for old in ("pod_front.stl", "pod_back.stl", "hood.stl"):
        (out / old).unlink(missing_ok=True)
    parts = {
        "shell": export(for_print_shell(shell()), out / "shell.stl"),
        "base": export(base(), out / "base.stl"),
        **{name: export(hood(t), out / f"{name}.stl", y_up=False) for name, t in HOODS.items()},
        "mount": export(mount(), out / "mount.stl", y_up=False),
        "tilt_stand": export(tilt_stand(), out / "tilt_stand.stl", y_up=False),
    }
    for name, tm in parts.items():
        print(f"{name:6s} watertight={tm.is_watertight} size={np.round(tm.extents, 1)} mm volume={tm.volume / 1000:.1f} cm3")
    print(f"outside: {OUT_W:.1f} wide x {IN_H + 2 * WALL:.1f} tall x {OUT_D:.1f} deep mm, plus the hood")
