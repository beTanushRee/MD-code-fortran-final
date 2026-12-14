import os
import subprocess
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import binned_statistic_2d

start_file, end_file = 1001, 1200
lsize = 46.0
grid_boxes = 10
output_dir = "plots_velocity"
os.makedirs(output_dir, exist_ok=True)

grids = []
valid_frames = []

for fnum in range(start_file, end_file + 1):
    fname = f"fort.{fnum}"
    if not os.path.exists(fname):
        continue

    # Columns: 0=x, 1=y, 6=v_mag
    data = np.loadtxt(fname, usecols=(0, 1, 6))
    if data.size == 0:
        continue

    grid, _, _, _ = binned_statistic_2d(
        data[:, 0],
        data[:, 1],
        data[:, 2],
        statistic="mean",
        bins=grid_boxes,
        range=[[0.0, lsize], [0.0, lsize]],
    )
    grids.append(np.nan_to_num(grid, nan=0.0).T)
    valid_frames.append(fnum)

if not grids:
    raise RuntimeError(f"No valid fort.{start_file}..{end_file} files found.")

all_grids = np.array(grids)
nonzero_vals = all_grids[all_grids > 0]
if nonzero_vals.size > 0:
    vmin = float(np.percentile(nonzero_vals, 5))
    vmax = float(np.percentile(nonzero_vals, 95))
else:
    vmin, vmax = 0.0, 1.0

if np.isclose(vmin, vmax):
    vmax = vmin + 1e-6

fig, ax = plt.subplots(figsize=(6.5, 5.5))
im = ax.imshow(
    grids[0],
    origin="lower",
    extent=(0, lsize, 0, lsize),
    cmap="viridis",  # Try "plasma" or "YlGnBu" if you want a slightly different tone
    interpolation="bicubic",
    vmin=vmin,
    vmax=vmax,
)

for i in range(1, grid_boxes):
    ax.axvline(i * (lsize / grid_boxes), color="white", linewidth=0.7, alpha=0.25)
    ax.axhline(i * (lsize / grid_boxes), color="white", linewidth=0.7, alpha=0.25)

cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
cbar.set_label(r"Local Average Speed $\langle V \rangle$", rotation=270, labelpad=15, fontsize=10)
ax.set_xticks([])
ax.set_yticks([])
title = ax.set_title("", fontsize=12, pad=10)
fig.tight_layout()

for fnum, grid in zip(valid_frames, grids):
    im.set_data(grid)
    title.set_text(f"Frame: {fnum}")
    fig.savefig(f"{output_dir}/frame_{fnum:05d}.png", dpi=200, bbox_inches="tight")

plt.close(fig)

subprocess.run(
    [
        "ffmpeg", "-y", "-framerate", "6", "-pattern_type", "glob",
        "-i", f"{output_dir}/frame_*.png",
        "-vf", "split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse",
        "-loop", "0", "velocity_flow.gif",
    ],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.STDOUT,
)
print("Done!")
