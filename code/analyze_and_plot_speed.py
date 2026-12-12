import os
import subprocess
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import binned_statistic_2d

start_file, end_file = 1000, 1200
lsize = 46.0
grid_boxes = 10
output_dir = "plots_velocity"
os.makedirs(output_dir, exist_ok=True)

fig, ax = plt.subplots(figsize=(6.5, 5.5))
im = ax.imshow(
    np.zeros((grid_boxes, grid_boxes)),
    origin="lower", extent=(0, lsize, 0, lsize),
    cmap="inferno", interpolation="bicubic", vmin=0.0, vmax=2.5,
)
for i in range(1, grid_boxes):
    ax.axvline(i * (lsize / grid_boxes), color="black", linewidth=0.8, alpha=0.15)
    ax.axhline(i * (lsize / grid_boxes), color="black", linewidth=0.8, alpha=0.15)

cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
cbar.set_label(r"Local Average Speed $\langle V \rangle$", rotation=270, labelpad=15, fontsize=10)
ax.set_xticks([]); ax.set_yticks([])
title = ax.set_title("", fontsize=12, pad=10)
fig.tight_layout()

for fnum in range(start_file, end_file + 1):
    fname = f"fort.{fnum}"
    if not os.path.exists(fname):
        continue

    # Read x (col 0), y (col 1), v_mag (col 6) directly from fort.*
    data = np.loadtxt(fname, usecols=(0, 1, 6))
    grid, _, _, _ = binned_statistic_2d(
        data[:, 0], data[:, 1], data[:, 2],
        statistic="mean", bins=grid_boxes, range=[[0.0, lsize], [0.0, lsize]],
    )
    im.set_data(np.nan_to_num(grid, nan=0.0).T)
    title.set_text(f"Frame: {fnum}")
    fig.savefig(f"{output_dir}/frame_{fnum:05d}.png", dpi=200)

plt.close(fig)

subprocess.run([
    "ffmpeg", "-y", "-framerate", "6", "-pattern_type", "glob",
    "-i", f"{output_dir}/frame_*.png",
    "-vf", "split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse",
    "-loop", "0", "velocity_flow.gif",
], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
print("Done!")
