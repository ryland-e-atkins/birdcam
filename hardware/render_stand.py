"""Mockup renders of the tilt stand, alone and with the camera on it."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import make_housing as H

S, B, M, St = H.shell(), H.base(), H.mount(), H.tilt_stand()
zs = [z for _, z in H.MOUNT_BOSSES]
cz = (max(zs) + min(zs)) / 2
mount_use = M.rotate([90, 0, 0]).translate([0, -H.WALL, cz])
skirt = (2 * H.HOOD_SCREW_R + 9 - (H.HOOD_ID + 2 * H.WALL)) / 2
hood = H.hood(18).rotate([180, 0, 0]).translate([0, H.LENS_Y, H.FRONT_WALL + 18 + skirt + H.WALL])
hinge = np.array([0, -H.WALL - (H.WALL + 0.6) - (H.PRONG_LEN - H.PRONG_R), cz])


def placed(m, th):
    return m.translate(list(-hinge)).rotate([90, 0, 0]).rotate([0, 0, 180]).rotate([th, 0, 0]).translate([0, 0, H.STAND_PIVOT_H])


def tm(m):
    me = m.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts))


def draw(ax, parts, elev, azim, title):
    light = np.array([0.3, -0.6, 0.75]); light /= np.linalg.norm(light)
    allv = []
    for m, col in parts:
        t = tm(m)
        shade = 0.35 + 0.65 * np.clip(t.face_normals @ light, 0, 1)
        ax.add_collection3d(Poly3DCollection(t.vertices[t.faces], facecolors=np.outer(shade, col), edgecolors="none"))
        allv.append(t.vertices)
    v = np.vstack(allv); lo, hi = v.min(0), v.max(0); c = (lo + hi) / 2; r = (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.view_init(elev, azim); ax.set_axis_off(); ax.set_title(title, fontsize=10)


case_col, stand_col, hood_col = np.array([0.32, 0.36, 0.34]), np.array([0.85, 0.55, 0.25]), np.array([0.25, 0.3, 0.45])
fig = plt.figure(figsize=(14, 6))
draw(fig.add_subplot(1, 3, 1, projection="3d"), [(St, stand_col)], 30, -55, "tilt_stand.stl")
for i, th in enumerate((0, 20)):
    parts = [(placed(S, th) + placed(B, th) + placed(mount_use, th), case_col), (placed(hood, th), hood_col), (St, stand_col)]
    draw(fig.add_subplot(1, 3, 2 + i, projection="3d"), parts, 12, -35, f"on the sill, tilted {th:+d}°")
plt.tight_layout(); plt.savefig("stand_mockup.png", dpi=90)

# side silhouettes through the middle: tilt range
fig, ax = plt.subplots(figsize=(10, 5))
for th, col in ((-25, "#c0504d"), (0, "#4a7a5c"), (35, "#4a5c9a")):
    asm = placed(S, th) + placed(B, th) + placed(mount_use, th) + placed(hood, th)
    for e in tm(asm).section(plane_origin=[0.5, 0, 0], plane_normal=[1, 0, 0]).discrete:
        ax.plot(e[:, 1], e[:, 2], color=col, lw=1)
    ax.plot([], [], color=col, label=f"{th:+d}°")
for e in tm(St).section(plane_origin=[0.5, 0, 0], plane_normal=[1, 0, 0]).discrete:
    ax.fill(e[:, 1], e[:, 2], color="#d98c40", alpha=.6)
ax.axhline(0, color="k", lw=1.5); ax.text(-120, 2, "window sill", fontsize=9)
ax.set_aspect("equal"); ax.legend(title="tilt"); ax.set_xlabel("mm, toward the window →"); ax.grid(alpha=.3)
ax.set_title("Tilt range on the stand: 25° down to 35° up")
plt.tight_layout(); plt.savefig("stand_tilt_range.png", dpi=90)
