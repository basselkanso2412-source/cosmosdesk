"""
16:9 photo of the DeepScan-BK357 LIVE page (cosmosdesk.vercel.app/live) for the daily X post.

Waits for the page's live data, then captures the title, the stat tiles and the sky map as one
16:9 PNG (about 3000 x 1700 px at the default 2x scale, well inside X's 5 MB image limit).

Usage: python scripts/live_snapshot.py [out.png] [--url URL]
Needs: pip install playwright && python -m playwright install --with-deps chromium
"""

import argparse
import sys

URL = 'https://cosmosdesk.vercel.app/live'
VIEW = 1800                  # wider than the page's 1100 px column, so the 16:9 frame fits
PAD = 22                     # css px of page background around the captured area


def snapshot(out, url=URL, scale=2):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        try:
            p = b.new_page(viewport={'width': VIEW, 'height': 1000}, device_scale_factor=scale)
            p.goto(url, wait_until='networkidle', timeout=90_000)
            p.wait_for_function("document.getElementById('t-stars').textContent.trim() !== '–'", timeout=60_000)
            p.wait_for_timeout(1500)          # let the sky map finish drawing
            # Keep only the title, the stat tiles and the sky map, so nothing is cut at the frame's edges.
            p.evaluate("""() => {
                const keep = [document.querySelector('main h1'), document.querySelector('.tiles'),
                              document.getElementById('sky').closest('.card')];
                for (const el of document.querySelector('main').children)
                    if (!keep.includes(el)) el.style.display = 'none';
                keep[0].style.marginBottom = '18px';
            }""")
            p.wait_for_timeout(300)
            box = p.evaluate("""() => {
                const t = document.querySelector('main h1').getBoundingClientRect();
                const m = document.getElementById('sky').closest('.card').getBoundingClientRect();
                return {top: t.top + scrollY, bottom: m.bottom + scrollY,
                        left: m.left, right: m.right};
            }""")
            h = box['bottom'] - box['top'] + 2 * PAD
            w = max(h * 16 / 9, box['right'] - box['left'] + 2 * PAD)
            h = w * 9 / 16                     # exact 16:9, centred on title + tiles + sky map
            x = (box['left'] + box['right'] - w) / 2
            y = max(0, (box['top'] + box['bottom'] - h) / 2)
            if x < 0 or x + w > VIEW:
                raise SystemExit(f'snapshot area {w:.0f}px wider than the {VIEW}px viewport')
            p.screenshot(path=out, full_page=True, clip={'x': x, 'y': y, 'width': w, 'height': h})
        finally:
            b.close()
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?', default='live_snapshot.png')
    ap.add_argument('--url', default=URL)
    a = ap.parse_args()
    print(snapshot(a.out, a.url))
    sys.exit(0)
