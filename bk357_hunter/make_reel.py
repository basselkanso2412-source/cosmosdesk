"""
BK357 reel — vertical 1080×1920 video for CosmosDesk / Instagram.

Every image is a real observation (ESA/Webb, ESA/Hubble, DSS sky survey) with its
official credit on screen; the transit segment is real TESS photometry; the
hunt numbers are read from the robots' own batch results.

Usage: .venv/Scripts/python make_reel.py
Output: results/reel/bk357_reel.mp4
"""

import json
import os

import numpy as np
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'assets')
W, H, FPS = 1080, 1920, 30
BG = (3, 7, 18)
TX, TX2, ACC, GRN, AMB = (232, 237, 245), (155, 168, 200), (0, 212, 255), (74, 222, 128), (251, 191, 36)
FONT = 'C:/Windows/Fonts/'


def font(name, size):
    return ImageFont.truetype(FONT + name, size)


F_TITLE, F_BIG, F_MED, F_SM, F_XS = (font('segoeuib.ttf', 92), font('segoeuib.ttf', 62), font('seguisb.ttf', 40),
                                     font('segoeui.ttf', 32), font('segoeui.ttf', 24))
F_MONO, F_MONO_SM = font('consola.ttf', 34), font('consola.ttf', 26)


def wrap(draw, text, f, width):
    lines = []
    for para in text.split('\n'):
        cur = ''
        for w in para.split(' '):
            test = (cur + ' ' + w).strip()
            if draw.textlength(test, font=f) <= width:
                cur = test
            else:
                lines.append(cur); cur = w
        lines.append(cur)
    return lines


def text_block(draw, y, text, f, fill, width=W - 140, align='center', spacing=1.25, alpha=1.0):
    lines = wrap(draw, text, f, width)
    lh = int(f.size * spacing)
    for ln in lines:
        tw = draw.textlength(ln, font=f)
        x = (W - tw) / 2 if align == 'center' else 70
        draw.text((x, y), ln, font=f, fill=fill + (int(255 * alpha),))
        y += lh
    return y


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def ken_burns(img, u, z0=1.0, z1=1.12, fit='cover', box=(W, H)):
    """Slow zoom on a real photo. u in [0,1]."""
    bw, bh = box
    iw, ih = img.size
    s = (max if fit == 'cover' else min)(bw / iw, bh / ih) * (z0 + (z1 - z0) * u)
    im = img.resize((max(1, int(iw * s)), max(1, int(ih * s))), Image.LANCZOS)
    canvas = Image.new('RGB', box, BG)
    canvas.paste(im, ((bw - im.width) // 2, (bh - im.height) // 2))
    return canvas


def fade(frame, i, n, fin=10, fout=10):
    a = min(1, i / fin, (n - 1 - i) / fout) if n > 1 else 1
    if a >= 1:
        return frame
    return Image.blend(Image.new('RGB', frame.size, BG), frame, max(0, a))


def gradient(h, top=True):
    g = np.linspace(1, 0, h) if top else np.linspace(0, 1, h)
    a = (g[:, None] * 235).astype(np.uint8).repeat(W, 1)
    over = Image.new('RGBA', (W, h), BG + (0,))
    over.putalpha(Image.fromarray(a))
    return over


# ── Scenes ──────────────────────────────────────────────────────────────────

def scene_title(n):
    bg = Image.open(os.path.join(A, 'dss_hd209458.jpg')).convert('RGB')
    for i in range(n):
        u = i / n
        fr = ken_burns(bg, u, 1.0, 1.15).convert('RGBA')
        fr = Image.alpha_composite(fr, Image.new('RGBA', (W, H), BG + (110,)))
        d = ImageDraw.Draw(fr)
        a = ease(i / 18)
        d.text((W / 2, 640), 'BK357 ROBOTS', font=F_MONO, fill=GRN + (int(255 * a),), anchor='mm')
        text_block(d, 700, 'Hunting real planets\nin real starlight', F_TITLE, TX, alpha=a)
        text_block(d, 1000, 'No artist impressions. Every image and every data point in this video is a real '
                   'telescope observation.', F_SM, TX2, width=820, alpha=ease((i - 25) / 18))
        d.text((W / 2, H - 70), 'Background: real Digitized Sky Survey photo around HD 209458 · STScI/CDS',
               font=F_XS, fill=(90, 104, 136, 255), anchor='mm')
        yield fade(fr.convert('RGB'), i, n)


def scene_photo(n, fname, kicker, title, body, credit):
    img = Image.open(os.path.join(A, fname)).convert('RGB')
    for i in range(n):
        u = i / n
        photo = ken_burns(img, u, 1.0, 1.08, fit='contain', box=(W, 1150))
        fr = Image.new('RGBA', (W, H), BG + (255,))
        fr.paste(photo, (0, 330))
        d = ImageDraw.Draw(fr)
        a = ease(i / 15)
        d.text((W / 2, 150), kicker, font=F_MONO_SM, fill=ACC + (int(255 * a),), anchor='mm')
        text_block(d, 190, title, F_BIG, TX, alpha=a)
        text_block(d, 1520, body, F_SM, TX2, width=900, alpha=ease((i - 10) / 15))
        text_block(d, H - 110, 'Credit: ' + credit, F_XS, (90, 104, 136), width=980)
        yield fade(fr.convert('RGB'), i, n)


def scene_text(n, kicker, lines, accent=AMB):
    for i in range(n):
        fr = Image.new('RGBA', (W, H), BG + (255,))
        d = ImageDraw.Draw(fr)
        d.text((W / 2, 620), kicker, font=F_MONO, fill=accent + (int(255 * ease(i / 12)),), anchor='mm')
        y = 700
        for k, (txt, f, col) in enumerate(lines):
            y = text_block(d, y, txt, f, col, width=900, alpha=ease((i - 8 - k * 14) / 14)) + 30
        yield fade(fr.convert('RGB'), i, n)


def scene_video(path):
    reader = imageio_ffmpeg.read_frames(path)
    meta = next(reader)
    w, h = meta['size']
    frames = list(reader)
    n = len(frames)
    for i, raw in enumerate(frames):
        im = Image.frombytes('RGB', (w, h), raw)
        if (w, h) != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        yield fade(im, i, n, 8, 8)


def scene_periodogram(n, res):
    img = Image.open(os.path.join(HERE, 'results', 'HD_209458', 'periodogram.png')).convert('RGB')
    img = img.resize((W - 40, int(img.height * (W - 40) / img.width)), Image.LANCZOS)
    b, m = res['bls'], res['match']
    for i in range(n):
        fr = Image.new('RGBA', (W, H), BG + (255,))
        d = ImageDraw.Draw(fr)
        a = ease(i / 12)
        d.text((W / 2, 420), 'HOW THE ROBOTS FOUND IT', font=F_MONO, fill=GRN + (int(255 * a),), anchor='mm')
        text_block(d, 470, 'They tested every orbital period from 12 hours to 15 days, without being told the answer.',
                   F_MED, TX, width=920, alpha=a)
        # reveal periodogram left→right
        reveal = int(img.width * ease((i - 10) / 40))
        if reveal > 0:
            fr.paste(img.crop((0, 0, reveal, img.height)), (20, 760))
        y = 760 + img.height + 60
        a2 = ease((i - 50) / 15)
        d.text((W / 2, y), f'Peak: {b["period"]:.5f} days', font=F_BIG, fill=GRN + (int(255 * a2),), anchor='mm')
        if m.get('catalog_period'):
            text_block(d, y + 70, f'Published value: {m["catalog_period"]:.5f} days.\nAgreement: '
                       f'{abs(m["period_error_ppm"]):.2f} parts per million.', F_SM, TX2, alpha=a2)
        text_block(d, y + 220, 'The smaller peaks are harmonics (½×, 2×), the reason robots must vet every signal.',
                   F_XS, (90, 104, 136), width=900, alpha=a2)
        yield fade(fr.convert('RGB'), i, n)


def hunt_stats():
    p = os.path.join(HERE, 'results', 'batch_mdwarfs', 'SUMMARY.json')
    if not os.path.exists(p):
        return None
    return json.load(open(p))


def main():
    out_dir = os.path.join(HERE, 'results', 'reel')
    os.makedirs(out_dir, exist_ok=True)
    res = json.load(open(os.path.join(HERE, 'results', 'HD_209458', 'result.json')))
    S = lambda s: int(s * FPS)

    scenes = [
        scene_title(S(4.5)),
        scene_photo(S(4), 'weic2421a.jpg', 'REAL PHOTO · JWST MIRI · 2024', 'Epsilon Indi Ab',
                    'A cold giant planet 12 light-years away, photographed directly. The star is blocked out '
                    '(dashed circle); the orange dot is the planet.',
                    'ESA/Webb, NASA, CSA, STScI, E. Matthews (Max Planck Institute for Astronomy)'),
        scene_photo(S(4), 'opo1129a.jpg', 'REAL PHOTO · HUBBLE NICMOS', 'HR 8799',
                    'Four giant planets, 129 light-years away, recovered from Hubble data taken in 1998.',
                    'NASA, ESA, and R. Soummer (STScI)'),
        scene_photo(S(4), 'weic2512.jpg', 'REAL PHOTO · JWST MIRI · 2025', 'TWA 7 b',
                    'Webb\'s first direct-imaging discovery: a planet about the mass of Saturn, in a gap in a dust ring.',
                    'ESA/Webb, NASA, CSA, A.M. Lagrange, M. Zamani (ESA/Webb)'),
        scene_text(S(5), 'THE PROBLEM', [
            ('Every planet ever photographed is a young, hot giant.', F_MED, TX),
            ('An Earth-like planet is about 10 billion times fainter than its star in visible light. '
             'No telescope today can photograph one.', F_SM, TX2),
            ('So BK357 watches for its shadow.', F_BIG, GRN)]),
        scene_photo(S(3.5), 'dss_hd209458.jpg', 'TARGET · REAL SKY SURVEY PHOTO', 'HD 209458',
                    'A Sun-like star 157 light-years away in Pegasus. It looks ordinary, but every 3.5 days something passes in front of it.',
                    'Digitized Sky Survey (DSS2), STScI / Palomar, via CDS hips2fits'),
        scene_video(os.path.join(HERE, 'results', 'HD_209458', 'transit_vertical.mp4')),
        scene_periodogram(S(5.5), res),
        scene_text(S(5), 'THE PLANET: HD 209458 b "OSIRIS"', [
            ('1.39 × Jupiter\'s size · 0.73 × its mass\nOrbit: 3.5 days · ~1,460 K', F_MED, TX),
            ('In 2000 it became the first planet ever seen transiting its star.', F_SM, TX2),
            ('The BK357 robots re-discovered it from raw starlight alone.', F_MED, GRN)], accent=ACC),
    ]

    st = hunt_stats()
    if st:
        scenes.append(scene_text(S(5.5), 'NOW HUNTING', [
            (f'The {st["stars_total"]} nearest red dwarfs to the Sun, all within 44 light-years', F_MED, TX),
            (f'{st["stars_searched"]} searched in TESS data · {len(st["known_recovered"])} known planet signals '
             f'recovered · {len(st["candidates"])} new signal(s) flagged for human review', F_SM, TX2),
            ('Real search. Real data. Every result checked twice.', F_MED, GRN)], accent=GRN))

    scenes.append(scene_text(S(4), 'COSMOSDESK', [
        ('BK357 Robots', F_TITLE, TX),
        ('cosmosdesk.vercel.app', F_MED, ACC),
        ('Data: NASA TESS (MAST) · NASA Exoplanet Archive · ESA Gaia · ESA/Webb · ESA/Hubble · DSS', F_XS, TX2)],
        accent=GRN))

    out = os.path.join(out_dir, 'bk357_reel.mp4')
    writer = imageio_ffmpeg.write_frames(out, (W, H), fps=FPS, codec='libx264', quality=8,
                                         pix_fmt_out='yuv420p', macro_block_size=8)
    writer.send(None)
    n = 0
    for sc in scenes:
        for fr in sc:
            writer.send(np.asarray(fr, dtype=np.uint8).tobytes()); n += 1
    writer.close()
    print(f'saved {out}  ({n} frames, {n / FPS:.1f} s)')


if __name__ == '__main__':
    main()
