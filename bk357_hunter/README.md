# BK357 Transit Hunter

An independent exoplanet transit search on raw space-telescope photometry, written for CosmosDesk.
It does not read answers from a catalogue: it measures starlight, finds periodic dips, vets them,
and only then checks whether the signal is already known.

## Pipeline

| Step | Robot | What it does | Reference |
|---|---|---|---|
| Targets | — | Red dwarfs from **ESA Gaia DR3** (parallax > 33.3 mas, ϖ/σ > 20, BP−RP > 1.84, G < 13.5), positions propagated with Gaia proper motions to the J2000 epoch of TESS Input Catalog coordinates | Gaia Collaboration 2023 |
| Photometry | BK-07 | Downloads **TESS SPOC 2-min PDCSAP light curves** from MAST (≤ 2 sectors) | Jenkins et al. 2016 |
| Cleaning | BK-07 | Removes upward outliers only (flares and cosmic rays; downward points are where transits are). Savitzky–Golay detrending with a ~1-day window | — |
| Search | BK-08 | **Box Least Squares**, durations 0.5–6 h, periods 0.5–15 d. Coarse grid over 10-min bins, then fine refinement around the 5 strongest peaks using the full baseline. Iterative: mask the found transits and search again (up to 3 signals) | Kovács, Zucker & Mazeh 2002 |
| Significance | BK-08 | Signal Detection Efficiency (SDE) of the periodogram peak; promotion threshold SDE ≥ 9 | Hippke & Heller 2019 |
| Vetting | BK-08 | Odd/even depth test (> 3σ → likely eclipsing binary at 2P); secondary-eclipse test; ≥ 3 transits; depth ≤ 5 % | standard TESS/Kepler vetting |
| Verification | BK-09 | 30″ positional match against the **NASA Exoplanet Archive** confirmed planets and **TOI** list, including period aliases (×½, ×2, ×⅓, ×3) | — |

**Safeguard:** if the archive cannot be reached, a signal is labelled `VERIFICATION FAILED` and can
never be reported as new.

## Validation

- **HD 209458 b** (the first planet ever seen transiting its star, Charbonneau et al. 2000), searched
  blind in TESS sectors 56 and 82: P = 3.52475 d, matching the published 3.52474859 d to
  **0.17 ppm**; depth 1.49 %; passes all vetting.
- The red-dwarf sample includes stars with known transiting planets. These act as built-in
  recovery controls (see `results/batch_mdwarfs/SUMMARY.json`).

## Limits (state these whenever results are shared)

- A "BK357 candidate" is a *signal worth checking*, not a planet. Confirmation needs pixel-level
  centroid analysis, ground-based follow-up photometry, high-resolution imaging and radial
  velocities.
- White-noise SNR overstates significance in the presence of red noise. SDE and visual
  inspection are the deciding criteria.
- TESS photometry around faint or crowded stars can be diluted by neighbours, which biases depths.
- With ≤ 2 sectors and periods ≤ 15 d, long-period habitable-zone planets of early M dwarfs are
  out of reach of this search.

## Files

- `hunt.py`: single-star search and verification
- `batch_hunt.py`: resumable multi-star hunt
- `render_transit.py`: transit video from real photometry (`--vertical` for 9:16)
- `make_reel.py`: CosmosDesk reel (real images with official credits)
- `EQUIPMENT_PLAN.md`: path to observations with your own telescope
