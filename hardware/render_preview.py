"""Render a quick PNG of the printed parts (for checking, not needed to print)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

fig = plt.figure(figsize=(15, 8))
for i, (name, elev, azim) in enumerate([("shell", 30, -60), ("base", 35, -60), ("hood_20deg", 25, -60), ("mount", 30, -60), ("tilt_stand", 30, -55)]):
    tm = trimesh.load(f"{name}.stl")
    ax = fig.add_subplot(2, 3, i + 1, projection="3d")
    light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
    shade = 0.35 + 0.65 * np.clip(tm.face_normals @ light, 0, 1)
    ax.add_collection3d(Poly3DCollection(tm.vertices[tm.faces], facecolors=np.outer(shade, [0.45, 0.6, 0.5]), edgecolors="none"))
    lo, hi = tm.bounds; c = (lo + hi) / 2; r = (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.view_init(elev, azim); ax.set_axis_off(); ax.set_title(f"{name}.stl (as printed)", fontsize=10)
plt.tight_layout(); plt.savefig("preview.png", dpi=80)
