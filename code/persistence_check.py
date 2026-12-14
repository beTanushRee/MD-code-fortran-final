import glob
import re
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import binned_statistic_2d
from scipy.ndimage import label

L = 146.0
DT_FRAME = 1.0          # igap * dt = 1000 * 0.001
N_SUBBOX = 10           # 10x10 grid (14.6 x 14.6 cells) for local polarization
VORT_GRID = 36          # ~4.05 spacing for coarse-grained vorticity field
VORT_THRESH = 0.22      # threshold on |curl(e)| to count vortex cores

files = sorted(
    [f for f in glob.glob("fort.[0-9]*") if re.match(r"^fort\.\d+$", f)],
    key=lambda s: int(s.split(".")[1])
)

times, p_glob, p_loc, n_vort, xi_len = [], [], [], [], []
dx_v = L / VORT_GRID

def correlation_length(x, y, ex, ey, L, max_r=60.0, bins=60):
    # Subsample 2500 particles for fast O(N_sub^2) minimum-image pair distances
    idx = np.random.default_rng(0).choice(len(x), size=min(2500, len(x)), replace=False)
    xs, ys, exs, eys = x[idx], y[idx], ex[idx], ey[idx]
    dx = xs[:, None] - xs[None, :]
    dy = ys[:, None] - ys[None, :]
    dx -= L * np.round(dx / L)
    dy -= L * np.round(dy / L)
    r = np.hypot(dx, dy)
    dot = exs[:, None] * exs[None, :] + eys[:, None] * eys[None, :]

    edges = np.linspace(0.5, max_r, bins + 1)
    r_centers = 0.5 * (edges[:-1] + edges[1:])
    c_r = np.zeros(bins)
    for b in range(bins):
        mask = (r >= edges[b]) & (r < edges[b + 1])
        c_r[b] = dot[mask].mean() if np.any(mask) else np.nan

    below = np.where(c_r <= 1.0 / np.e)[0]
    return r_centers[below[0]] if len(below) > 0 else max_r

for k, fname in enumerate(files):
    data = np.loadtxt(fname)
    x, y, ex, ey = data[:, 0], data[:, 1], data[:, 2], data[:, 3]
    times.append(k * DT_FRAME)

    # 1. Global polarization
    p_glob.append(np.hypot(ex.mean(), ey.mean()))

    # 2. Local polarization in sub-boxes
    bx = binned_statistic_2d(x, y, ex, statistic="mean", bins=N_SUBBOX, range=[[0, L], [0, L]])[0]
    by = binned_statistic_2d(x, y, ey, statistic="mean", bins=N_SUBBOX, range=[[0, L], [0, L]])[0]
    valid = ~np.isnan(bx)
    p_loc.append(np.nanmean(np.hypot(bx[valid], by[valid])))

    # 3. Coarse-grained vorticity & vortex count (periodic central differences)
    gx = binned_statistic_2d(x, y, ex, statistic="mean", bins=VORT_GRID, range=[[0, L], [0, L]])[0]
    gy = binned_statistic_2d(x, y, ey, statistic="mean", bins=VORT_GRID, range=[[0, L], [0, L]])[0]
    gx = np.nan_to_num(gx, nan=0.0)
    gy = np.nan_to_num(gy, nan=0.0)
    dey_dx = (np.roll(gy, -1, axis=0) - np.roll(gy, 1, axis=0)) / (2.0 * dx_v)
    dex_dy = (np.roll(gx, -1, axis=1) - np.roll(gx, 1, axis=1)) / (2.0 * dx_v)
    omega_z = dey_dx - dex_dy
    _, count = label(np.abs(omega_z) > VORT_THRESH)
    n_vort.append(count)

    # 4. Spatial correlation length
    xi_len.append(correlation_length(x, y, ex, ey, L))

fig, axes = plt.subplots(3, 1, figsize=(8, 9), sharex=True)

axes[0].plot(times, p_glob, label=r"Global $P(t)$", lw=2, color="#d62728")
axes[0].plot(times, p_loc, label=r"Local $P_{\mathrm{local}}(t)$", lw=2, color="#1f77b4")
axes[0].set_ylabel("Polarization")
axes[0].set_ylim(0, 1.05)
axes[0].legend(frameon=False)

axes[1].plot(times, n_vort, lw=2, color="#2ca02c")
axes[1].set_ylabel(r"Vortex cores $N_v(t)$")

axes[2].plot(times, xi_len, lw=2, color="#9467bd")
axes[2].set_ylabel(r"Correlation length $\xi(t)$")
axes[2].set_xlabel("Simulation time $t$")

for ax in axes:
    ax.grid(True, alpha=0.25)

plt.tight_layout()
plt.savefig("vortex_persistence_diagnostics.png", dpi=300)
