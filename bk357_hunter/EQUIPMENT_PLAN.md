# BK357 — Plan for your own telescope observations

Goal: BK357 robots that **find** candidates in space-telescope data, then **observe and track
real planets with your own telescope**, feeding results into professional projects.

Prices below came from web searches in December 2026. Check them before buying.

---

## What a backyard telescope can and cannot detect

| Signal | Typical depth | Amateur-detectable? |
|---|---|---|
| Hot Jupiter (e.g. HD 209458 b) | 1–2 % | **Yes.** An 8" telescope records this clearly |
| Neptune around a red dwarf | 0.3–1 % | Yes, with good conditions and technique |
| Earth around a red dwarf (e.g. TRAPPIST-1) | ~0.5–0.8 %, but the stars are very faint | Hard. Needs large apertures |
| Earth around a Sun-like star | ~0.008 % | **No.** Needs space telescopes |

Amateurs don't compete with TESS on discovery. They **time** transits, and that is scientifically
valuable: the predicted transit time of a known planet drifts as uncertainties accumulate, and
missions like JWST and ESA's Ariel need accurate predictions to schedule their observations.

---

## Option A — No hardware (free, available now)

1. **BK357 TESS hunter** (`hunt.py`, `batch_hunt.py`). Your own blind search of raw space-telescope
   photometry. Strong candidates can be submitted to NASA's ExoFOP as *Community TOIs* (CTOIs).
2. **NASA Exoplanet Watch** lets you request archival observations and process them with NASA's
   EXOTIC software. No telescope needed.

## Option B — Rent robotic telescopes (low cost, start this month)

- **iTelescope.net.** Standard plans are listed at $39.95 and $89.95 per 28 days; premium plans at
  $159.95, $289.95 and $489.95 per 28 days. Each telescope has its own hourly rate in points
  (1 point = $1). A free trial is available, and live imaging is free above 75 % moon illumination.
  ([standard plans](https://www.itelescope.net/standard-plans),
  [premium](https://www.itelescope.net/pricing-premium),
  [rate FAQ](https://support.itelescope.net/support/solutions/articles/222670-how-much-does-each-telescope-cost-to-use-))
- A 2–4 hour transit window on a mid-size telescope costs roughly tens to a few hundred dollars.
  Work out the exact cost per transit from the current rate sheet.
- **First targets:** bright hot Jupiters with deep transits (HD 209458 b, HD 189733 b, WASP-12 b).

## Option C — Smart telescope (easiest owned option)

- **Unistellar Odyssey Pro.** List price about $4,000–4,600, often discounted. Owners can join
  SETI Institute / NASA citizen-science exoplanet-transit campaigns. Unistellar's network helped
  refine the period of TOI-3799.01.
  ([product](https://shop.unistellar.com/products/odyssey-pro),
  [review](https://www.universetoday.com/articles/review-unistellars-new-odyssey-pro-smart-telescope))
- Limitation: its small aperture (85 mm) restricts it to bright stars with deep transits.

## Option D — Your own photometry observatory (most capable)

NASA Exoplanet Watch asks for at least a 6-inch telescope with a tracking mount, a camera and
control software. Most experienced transit observers use 8 inches or more.
([NASA: how to observe](https://science.nasa.gov/citizen-science/exoplanet-watch/how-to-contribute/how-to-observe/))

Typical configuration:
- **Telescope:** 8–11" (200–280 mm). A Ritchey–Chrétien or Schmidt–Cassegrain is typical.
- **Mount:** German equatorial with a payload comfortably above the telescope plus camera, and
  autoguiding.
- **Camera:** cooled **monochrome** CMOS astronomy camera. Cooling keeps noise stable through a
  multi-hour transit.
- **Filter:** a photometric filter (e.g. Sloan r′ or Johnson R) for calibrated, comparable data.
- **Guiding:** guide scope and guide camera. Keeping the star on the same pixels is the single
  biggest factor in amateur photometric precision.
- **Software (free):** N.I.N.A. for automation, EXOTIC (NASA) or AstroImageJ for photometry, plus
  the BK357 pipeline.
- **Site:** a dark, steady sky matters as much as aperture. A remote-hosted observatory is an option.

Rough total cost for options C/D: several thousand to around ten thousand dollars depending on
aperture and mount. I'll price a specific parts list once you choose a budget.

---

## Where your observations go (so they count scientifically)

1. **ExoClock** (ESA Ariel mission). Observers record transits of Ariel targets, measure precise
   mid-transit times and upload them. ESA reports that most of the project's observations come
   from small and medium telescopes run by amateurs.
   ([ESA](https://www.esa.int/Science_Exploration/Space_Science/Ariel/ExoClock_a_timely_collaboration),
   [ExoClock IV paper, 2025](https://arxiv.org/pdf/2511.14407))
2. **NASA Exoplanet Watch.** Contributes transit timings that keep JWST and other missions'
   predictions accurate.
3. **TESS Follow-up (TFOP SG1).** Ground-based checks of TESS candidates. Members must show
   high photometric precision; this is the long-term goal once the observatory performs well.

---

## How BK357 connects it all

```
TESS raw light curves ──► BK357 hunter (blind BLS + vetting) ──► candidates
                                                                     │
Your telescope / rented telescope ──► BK357 photometry (planned) ◄───┘  (predict transit windows,
          │                                                              observe, confirm or reject)
          └──► transit times ──► ExoClock / Exoplanet Watch / ExoFOP
```

Next software step once you have images: a BK357 photometry module that reads your FITS frames,
measures the target against comparison stars, fits the transit and produces the upload files.
