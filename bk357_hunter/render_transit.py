"""
Render a transit video from REAL TESS photometry produced by hunt.py.

Top: star + planet silhouette, drawn to scale from the measured transit
     (Rp/R* and impact parameter from the archive when available, else from
     the measured depth). The drawing is illustrative geometry — no telescope
     can resolve the disc of another star this way.
Bottom: the actual TESS brightness measurements, phase-folded on the period
     the BK357 robots found blindly, revealed in sync with the planet's motion.

Usage: .venv/Scripts/python render_transit.py "HD 209458" [--seconds 18] [--vertical]
"""

import argparse
import json
import math
import os

import numpy as np
import imageio_ffmpeg
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter
from matplotlib.patches import Circle

from hunt import slug, HERE

plt.rcParams['animation.ffmpeg_path'] = imageio_ffmpeg.get_ffmpeg_exe()
BG, TX, TX2, ACC, GRN = '#030712', '#e8edf5', '#9ba8c8', '#00d4ff', '#4ade80'


def star_rgb(teff):
    """Approximate perceived colour of a blackbody of temperature teff (Tanner Helland fit)."""
    t = max(1000, min(40000, teff)) / 100
    r = 255 if t <= 66 else 329.7 * (t - 60) ** -0.1332
    g = 99.47 * math.log(t) - 161.1 if t <= 66 else 288.1 * (t - 60) ** -0.0755
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5 * math.log(t - 10) - 305.0)
    return np.clip(np.array([r, g, b]) / 255, 0, 1)


def star_image(teff, n=700, u1=0.40, u2=0.25):
    """Quadratic limb-darkened stellar disc (coefficients typical of the TESS band; display only)."""
    y, x = np.mgrid[-1.3:1.3:n * 1j, -1.3:1.3:n * 1j]
    r2 = x ** 2 + y ** 2
    mu = np.sqrt(np.clip(1 - r2, 0, 1))
    I = 1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2
    rgba = np.zeros((n, n, 4))
    rgba[..., :3] = np.clip(star_rgb(teff) * I[..., None] * 1.05, 0, 1)
    rgba[..., 3] = (r2 <= 1).astype(float)
    glow = np.exp(-np.clip(np.sqrt(r2) - 1, 0, None) * 14) * (r2 > 1) * 0.35 * (r2 < 1.69)
    rgba[..., :3] += star_rgb(teff) * glow[..., None]
    rgba[..., 3] = np.maximum(rgba[..., 3], glow)
    return np.clip(rgba, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('target')
    ap.add_argument('--seconds', type=float, default=18)
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--vertical', action='store_true', help='1080×1920 reel format')
    a = ap.parse_args()

    d = os.path.join(HERE, 'results', slug(a.target))
    R = json.load(open(os.path.join(d, 'result.json')))
    L = np.load(os.path.join(d, 'lightcurve.npz'))
    b = R['bls']
    P, t0, dur = b['period'], b['t0'], b['duration']

    # Archive geometry (published fits) if this is a known planet, else from our measured depth
    cat = next((p for p in R['archive']['confirmed']
                if R['match'].get('name') == p['pl_name']), None)
    k = (cat or {}).get('pl_ratror') or math.sqrt(max(b['depth'], 1e-6))
    imp = (cat or {}).get('pl_imppar') or 0.0
    teff = (cat or {}).get('st_teff') or 5800
    geom_src = 'published fit (NASA Exoplanet Archive)' if cat and cat.get('pl_ratror') else 'BK357 measured depth'
    T14 = ((cat or {}).get('pl_trandur') or dur * 24) / 24  # days

    # Phase-fold the REAL data on the robots' own period
    t, f = L['t'], L['f']
    ph = ((t - t0 + 0.5 * P) % P) - 0.5 * P          # days from mid-transit
    win = 1.0 * T14                                   # show ±1 transit duration
    sel = np.abs(ph) < win
    x_h, y_pct = ph[sel] * 24, (f[sel] - 1) * 100
    order = np.argsort(x_h); x_h, y_pct = x_h[order], y_pct[order]
    # 10-minute bins of the real data
    edges = np.arange(-win * 24, win * 24 + 1e-9, 10 / 60)
    idx = np.digitize(x_h, edges)
    bx = np.array([x_h[idx == i].mean() for i in range(1, len(edges)) if np.any(idx == i)])
    by = np.array([y_pct[idx == i].mean() for i in range(1, len(edges)) if np.any(idx == i)])

    n_tr = b['n_transits']
    depth_pct = b['depth'] * 100

    # ── Figure ──────────────────────────────────────────────────────────────
    if a.vertical:
        fig = plt.figure(figsize=(10.8, 19.2), dpi=100)
        ax_star = fig.add_axes([0.06, 0.50, 0.88, 0.32])
        ax_lc = fig.add_axes([0.12, 0.17, 0.82, 0.27])
    else:
        fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
        ax_star = fig.add_axes([0.05, 0.47, 0.90, 0.38])
        ax_lc = fig.add_axes([0.08, 0.145, 0.86, 0.28])
    fig.patch.set_facecolor(BG)

    # Star panel
    ax_star.set_facecolor(BG); ax_star.set_aspect('equal'); ax_star.axis('off')
    span = 2.6
    ax_star.set_xlim(-span, span); ax_star.set_ylim(-1.25, 1.25)
    rng = np.random.default_rng(357)
    sx, sy = rng.uniform(-span, span, 220), rng.uniform(-1.25, 1.25, 220)
    far = np.hypot(sx, sy) > 1.25
    ax_star.scatter(sx[far], sy[far], s=rng.uniform(0.2, 2.5, far.sum()), c='white', alpha=0.5, lw=0)
    ax_star.imshow(star_image(teff), extent=[-1.3, 1.3, -1.3, 1.3],
                   zorder=2, interpolation='bilinear')
    planet = Circle((0, -imp), k, color='#05070d', zorder=3)
    ax_star.add_patch(planet)
    ax_star.plot([-span, span], [-imp, -imp], color=ACC, lw=0.6, ls=(0, (2, 6)), alpha=0.35, zorder=1)

    # Light-curve panel
    ax_lc.set_facecolor(BG)
    for s in ax_lc.spines.values(): s.set_color('#1e2d55')
    ax_lc.tick_params(colors=TX2, labelsize=13)
    ax_lc.set_xlim(-win * 24, win * 24)
    lo = min(np.percentile(y_pct, 0.5), by.min()) - 0.1 * depth_pct
    hi = np.percentile(y_pct, 99.5) + 0.1 * depth_pct
    ax_lc.set_ylim(lo, hi)
    ax_lc.set_xlabel('Hours from mid-transit', color=TX2, fontsize=15)
    ax_lc.set_ylabel('Brightness change (%)', color=TX2, fontsize=15)
    ax_lc.axhline(0, color='#1e2d55', lw=1)
    raw = ax_lc.scatter([], [], s=4, c='#5a6888', alpha=0.45, lw=0, label='Real TESS 2-min measurements')
    binl, = ax_lc.plot([], [], 'o-', color=ACC, ms=6, lw=2, label='10-minute averages')
    cursor = ax_lc.axvline(-win * 24, color=GRN, lw=1.2, alpha=0.8)
    ax_lc.legend(loc='lower left', facecolor=BG, edgecolor='#1e2d55', labelcolor=TX, fontsize=12)

    # Text
    yT = 0.955 if not a.vertical else 0.95
    name = R["match"].get("name", a.target)
    title = f'{name} — a real planet dimming its star' if not a.vertical else f'{name}\na real planet dimming its star'
    fig.text(0.5, yT, title, ha='center', va='top' if a.vertical else 'baseline', color=TX,
             fontsize=30 if not a.vertical else 40, weight='bold', linespacing=1.25)
    sectors_txt = f'NASA TESS · sectors {", ".join(map(str, R["sectors"]))}'
    counts_txt = f'{R["n_points"]:,} brightness measurements · {n_tr} transits folded'
    sub = f'{sectors_txt} · {counts_txt}' if not a.vertical else f'{sectors_txt}\n{counts_txt}'
    fig.text(0.5, yT - (0.035 if not a.vertical else 0.075), sub, va='top' if a.vertical else 'baseline', ha='center', color=TX2, fontsize=15 if not a.vertical else 17, wrap=True)
    readout = fig.text(0.5, 0.445 if not a.vertical else 0.465, '', ha='center', color=GRN,
                       fontsize=22 if not a.vertical else 19, family='monospace', weight='bold')
    m = R['match']
    found = (f'BK357 blind search: P = {P:.5f} d, depth {depth_pct:.2f}%, SNR {b["snr"]:.0f}, vetting {b["verdict"].split(" ")[0]}')
    if m.get('catalog_period'):
        found += f'\nCatalogue period {m["catalog_period"]:.5f} d → robots agree to {abs(m.get("period_error_ppm", 0)):.2f} ppm'
    fig.text(0.5, 0.032 if not a.vertical else 0.09, found, ha='center', color=TX, fontsize=14 if not a.vertical else 16,
             family='monospace')
    sep = ' ' if not a.vertical else '\n'
    fig.text(0.5, 0.008 if not a.vertical else 0.02,
             f'Dots = real measurements (NASA/MIT TESS, SPOC pipeline, via MAST).{sep}Star & planet drawn to scale '
             f'(Rp/R* = {k:.3f}, b = {imp:.2f}; {geom_src});{sep}the disc itself is illustrative.',
             ha='center', color='#5a6888', fontsize=11 if not a.vertical else 12, wrap=True)

    # Motion: planet crosses the chord in T14
    chord = math.sqrt(max((1 + k) ** 2 - imp ** 2, 1e-6))
    n_frames = int(a.seconds * a.fps)
    hold = int(1.2 * a.fps)

    def frame(i):
        u = min(1.0, max(0.0, (i - hold) / (n_frames - 2 * hold)))
        dt_h = -win * 24 + u * 2 * win * 24
        xp = dt_h / (T14 * 24 / 2) * chord
        planet.center = (xp, -imp)
        cursor.set_xdata([dt_h, dt_h])
        m_raw = x_h <= dt_h
        raw.set_offsets(np.c_[x_h[m_raw], y_pct[m_raw]])
        m_b = bx <= dt_h
        binl.set_data(bx[m_b], by[m_b])
        cur = by[m_b][-1] if m_b.any() else 0.0
        state = 'IN TRANSIT' if abs(xp) < 1 + k else 'out of transit'
        readout.set_text(f'{dt_h:+6.2f} h   measured brightness {cur:+.3f}%   {state}')

    out = os.path.join(d, 'transit_vertical.mp4' if a.vertical else 'transit.mp4')
    w = FFMpegWriter(fps=a.fps, bitrate=6000, codec='libx264', extra_args=['-pix_fmt', 'yuv420p'])
    with w.saving(fig, out, dpi=100):
        for i in range(n_frames):
            frame(i); w.grab_frame(facecolor=BG)
        for _ in range(hold): w.grab_frame(facecolor=BG)
    # Still frame at mid-transit for thumbnails
    frame(n_frames // 2)
    fig.savefig(os.path.join(d, 'transit_still.png'), facecolor=BG, dpi=60)
    print('saved', out)


if __name__ == '__main__':
    main()
