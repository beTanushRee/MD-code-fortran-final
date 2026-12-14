import os
import subprocess
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import binned_statistic_2d

start_file, end_file = 1001, 1200
lsize = 46.0
grid_n = 15  # Grid resolution for smooth streamlines
output_dir = "plots_flow"
os.makedirs(output_dir, exist_ok=True)

# Pre-compute (VX, VY) grids across frames to set a calm, consistent speed scale
vx_grids, vy_grids, speed_grids, valid_frames = [], [], [], []
edges = np.linspace(0.0, lsize, grid_n + 1)
centers = 0.5 * (edges[:-1] + edges[1:])
X, Y = np.meshgrid(centers, centers)

for fnum in range(start_file, end_file + 1):
    fname = f"fort.{fnum}"
    if not os.path.exists(fname):
        continue

    # Columns: 0=x, 1=y, 4=vx, 5=vy
    data = np.loadtxt(fname, usecols=(0, 1, 4, 5))
    x, y, vx, vy = data[:, 0], data[:, 1], data[:, 2], data[:, 3]

    vx_g, _, _, _ = binned_statistic_2d(x, y, vx, statistic="mean", bins=edges)
    vy_g, _, _, _ = binned_statistic_2d(x, y, vy, statistic="mean", bins=edges)

    # Fill empty cells with 0 so streamplot doesn't break on NaNs
    vx_g = np.nan_to_num(vx_g, nan=0.0).T
    vy_g = np.nan_to_num(vy_g, nan=0.0).T
    speed_g = np.hypot(vx_g, vy_g)

    vx_grids.append(vx_g)
    vy_grids.append(vy_g)
    speed_grids.append(speed_g)
    valid_frames.append(fnum)

all_speeds = np.array(speed_grids)
vmin = float(np.percentile(all_speeds[all_speeds > 0], 5))
vmax = float(np.percentile(all_speeds[all_speeds > 0], 95))

for fnum, vx_g, vy_g, speed_g in zip(valid_frames, vx_grids, vy_grids, speed_grids):
    fig, ax = plt.subplots(figsize=(6.5, 5.5))

    strm = ax.streamplot(
        X, Y, vx_g, vy_g,
        color=speed_g,
        cmap="cividis",
        norm=plt.Normalize(vmin=vmin, vmax=vmax),
        density=1.2,
        linewidth=1.1,
        arrowsize=1.0,
    )

    cbar = fig.colorbar(strm.lines, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Flow speed", rotation=270, labelpad=15, fontsize=10)

    ax.set_xlim(0, lsize)
    ax.set_ylim(0, lsize)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(f"Frame: {fnum}", fontsize=12, pad=10)

    fig.tight_layout()
    fig.savefig(f"{output_dir}/frame_{fnum:05d}.png", dpi=200)
    plt.close(fig)

subprocess.run([
    "ffmpeg", "-y", "-framerate", "6", "-pattern_type", "glob",
    "-i", f"{output_dir}/frame_*.png",
    "-vf", "split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse",
    "-loop", "0", "velocity_flow.gif",
], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
print("Done!")
