# Lazara Protection Feathering

Date: 2026-12-05

Status: generated implementation; deterministic source/model checks pass;
live ReShade compilation and visual transition acceptance remain pending.

## Scope

Add independent transition widths to the four source-protection thresholds
without changing their fully protected regions, pass count or color-sample
sites.

Baseline: staging commit
`880aecc6df02bcabd36f191b941ab3b0bd0d8e42` on
`upgrade/lazara-invariants-20261204`.

## Contract

| Protection | Full-protection side | Feather direction |
|---|---|---|
| Pure color | saturation at or above threshold | downward from threshold |
| Color variance | saturation at or below threshold | upward from threshold |
| Dark range | luma at or below dark boundary | upward from boundary |
| Light range | luma at or above light boundary | downward from boundary |

Every feather control:

- uses percentage units;
- ranges from 0% to 25%;
- moves in 0.1% increments;
- defaults to 0%, preserving the previous hard threshold.

Within a feather band, the protection mask follows `smoothstep`. The midpoint
therefore produces 0.5 protection. Final effect authority and output-dither
amplitude are multiplied by one minus the combined protection mask.

## Validation

`python -B tools/test_lazara_correction.py`

Result: **PASS — 15/15**.

New deterministic cases use 10% feather bands and place source purity or luma
at each midpoint:

- pure color: threshold 80%, input purity 75%;
- color variance: threshold 20%, input purity 25%;
- dark range: boundary 10%, input luma 15%;
- light range: boundary 90%, input luma 85%.

All four return 0.5 protection within numerical tolerance. Source inspection
also verifies 0.1% steps and zero defaults for all feather controls.

DXC preprocessing with `__RESHADE__=60000` exits successfully with no
diagnostics and retains all four feathered production paths.

## Boundary

This establishes scalar mask behavior only. Controlled gradients and live
content must determine whether the transition widths avoid visible boundaries
without protecting too much of the image. DXC preprocessing is not a ReShade
FX compile, and no GPU performance claim is made.
