# Lazara Source-Protection Controls

Date: 2026-12-05  
Status: generated implementation; deterministic source/model checks pass;
live ReShade compilation and visual threshold acceptance remain pending.

## Scope

Add user-controlled source-return protection for the opposite side of pure
color and for dark and light ranges, without changing Lazara's pass count or
physical color-sample sites.

Baseline: staging commit
`d1071a2c8eb6e28a3178e4c671ac610b0d7422d1` on
`upgrade/lazara-invariants-20261204`.

## Control contract

| Control | Match rule | Zero behavior | Granularity |
|---|---|---|---:|
| Pure Color Protect Threshold (%) | source HSV-style saturation is at or above threshold | Off | 0.1% |
| Color Variance Protect Threshold (%) | source HSV-style saturation is at or below threshold | Off | 0.1% |
| Dark Range Protect (%) | normalized SDR source luma is at or below selected range | Off | 0.1% |
| Light Range Protect (%) | normalized SDR source luma is within the selected range below white | Off | 0.1% |

“Purity” and “color variance” are UI terms for the source RGB HSV-style
saturation proxy `(max(RGB) - min(RGB)) / max(RGB)`. They are not spectral,
material or perceptual classifications.

The four masks combine by maximum. A matching pixel receives zero final effect
authority and zero dither amplitude, returning the sampled source exactly in
recovery and degradation modes.

## Diagnostics

The `View` selector exposes:

1. Pure Color Protection;
2. Color Variance Protection;
3. Dark Protection;
4. Light Protection;
5. Combined Source Protection.

## Validation

`python -B tools/test_lazara_correction.py`

Result: **PASS — 14/14**.

New discriminators cover:

- low-purity protection disabled, inside, outside and at a fractional 20.5%
  threshold;
- dark protection at and immediately outside a 12.5% range;
- light protection at and immediately outside a 12.5% range;
- all four UI steps fixed at 0.1%;
- combined protection forcing zero output authority.

The shader remains one pass with eight physical `OCCULT_RM_LoadColor` sites.

## Boundary

The thresholds are hard gates and may expose visible transitions in some
images. Controlled gradients and live scenes must determine whether future
feather controls are warranted. Static checks do not establish visual quality,
ReShade runtime compatibility, colorimetric correctness or GPU cost.
