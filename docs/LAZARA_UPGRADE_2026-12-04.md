# Lazara Invariant Upgrade

Date: 2026-12-04  
Status: generated implementation; deterministic source/model checks pass;
live ReShade compilation, controlled visual comparison and GPU measurement
remain pending.

## Scope

Upgrade Lazara's correctness and spatial evidence model before attempting to
reduce its sample or arithmetic cost. Preserve the published control surface,
single-pass structure and eight physical color-load sites.

## Source basis

- `alia-june/ethical-and-intellectual-theory`, commit
  `7cdbca9815e6823e47012203435b202e657cd855`, preliminary Lazara comparative
  assessment;
- `dastardlyrat/lazara`, merged correction commit
  `babf4c874ca71413b1b44f92112ff04d0b9d1544`;
- `OCCULT_lazara.fx` and `tools/test_lazara_correction.py` on this upgrade
  branch.

The assessment identifies neutral preservation and equal-weight directional
bias as weaknesses. It does not assert visual superiority, colorimetric
accuracy or measured efficiency.

## Discriminators

### Neutral axis

An independently transcribed CPU model of the published default path produced
the following representative chroma leaks on uniform gray inputs:

| Input gray | Derived output | Chroma leak |
|---:|---|---:|
| 0.10 | `(0.073543, 0.066180, 0.066180)` | 0.007362 |
| 0.25 | `(0.250944, 0.221338, 0.221338)` | 0.029606 |
| 0.50 | `(0.503862, 0.497461, 0.497461)` | 0.006402 |
| 0.75 | `(0.763675, 0.755832, 0.755832)` | 0.007843 |
| 0.90 | `(0.906427, 0.905894, 0.905894)` | 0.000533 |

These are derived model values, not ReShade captures. They demonstrate that a
soft guard is not an invariant.

### Four-way palette order

The strongest/runner-up model selected red for red/red/blue/blue and blue for
blue/blue/red/red when all four weights were 0.5. The prior regression covered
only a two-candidate conflict and did not discriminate this failure.

## Implementation

1. All four cardinal samples contribute to a weighted RGB palette mean.
2. Weighted color dispersion reduces palette authority when the neighborhood
   contains conflicting chromatic evidence.
3. Candidate ordering no longer selects a palette winner.
4. After recovery, degradation and chromatic splitting, source-neutral pixels
   are projected onto the neutral axis using the candidate's resulting luma.
5. Dither remains scalar across RGB, so it does not break the neutral axis.
6. `Pure Color Protect Threshold (%)` optionally treats source RGB saturation
   as an HSV-style purity proxy. At or above the chosen percentage, effect and
   dither authority are both zero. Zero disables the option.

## Validation

`python -B tools/test_lazara_correction.py`

Result: **PASS — 12/12**.

New discriminators cover:

- 24 positional permutations of red/red/blue/blue equal evidence;
- 24 permutations of an unequal weighted four-color field;
- five uniform-gray cases with exact zero output chroma;
- production placement of the neutral-axis projection;
- disabled, boundary, below-threshold and fully saturated pure-color cases,
  including exact protected-source return.

Existing tests continue to cover gamut headroom, chromatic boundary weighting,
zero-strength identity, one-time highlight protection, bounded optional
dithering, sample-site budget, required source contracts and balanced source
delimiters.

DXC include preprocessing with `__RESHADE__=60000` also exits successfully with
no diagnostics. The generated preprocessed file contains the neutral-axis and
pure-color helpers and their production call sites. This proves preprocessing
closure only; DXC preprocessing is not a ReShade FX compile.

## Boundary and next gate

This upgrade does not establish live compilation, visual quality, colorimetric
accuracy, HDR behavior or GPU cost. The material-boundary guard remains an
image-space heuristic.

Before making Lazara lean:

1. compile in ReShade and preserve diagnostics;
2. capture controlled neutral, equal-evidence, muted, saturated, highlight and
   gradient scenes;
3. decide the display-encoded SDR versus linear-light contract;
4. profile the current shader on named hardware;
5. optimize only behavior covered by the accepted fixtures.
