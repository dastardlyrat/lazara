# Lazara

**Public discovery:** [Research directory](https://dastardlyrat.github.io/research.html) · [Machine index](https://dastardlyrat.github.io/machine.html) · [Component map](https://dastardlyrat.github.io/repositories/lazara/index.json). Reference-only navigation; no execution or production authority.

Lazara is a ReShade color effect for recovering muted scene color from evidence
already present in the image. It can also reverse direction and deliberately
degrade color without discarding the source brightness structure.

The effect does not assign a preferred hue. Red, green, blue, amber, cyan,
violet, skin and earth tones are treated from the same source-derived evidence
model.

**Status:** source and recorded static/model checks are available. Live ReShade
compilation and visual acceptance remain pending; the gallery is a supplied
comparison set, not a complete validation record.

**Explore:** [Gallery](#gallery) · [Method](#what-it-does) ·
[Recovery and degradation](#recovery-and-degradation) ·
[Core and revival package](#core-and-revival-package) ·
[Processing path](#processing-path) ·
[Installation](#installation) · [Controls](#main-controls) ·
[Development](#work-on-lazara) · [Validation](#validation-status).

## Core and revival package

This repository contains the individual `OCCULT_lazara` color effect and its
required headers. The public
[Lazara ReShade Revival Package](https://github.com/dastardlyrat/Lazara-Reshade-Revival-Package)
provides a preset and a larger, ordered effect stack around that core.

The 27 November 2026 source comparison found the package's bundled
`vendor/lazara/rm/effects/OCCULT_lazara.fx` byte-identical to this repository's
shader at source revision `2c28697a344fb988d784ed31f4d65b107821327b`.
The package lock records that revision. Its nested copy is the same core,
with additional capabilities supplied by the surrounding effects.

| Surface | Responsibility |
|---|---|
| Lazara core | Source-derived color recovery, bounded muted-hue migration, intentional color degradation, and diagnostic views. |
| Revival package | An 18-technique preset across 15 effect files, including independent color/luma/detail caches, lighting, guided detail, denoising, and final cleanup. |

Those caches, lighting stages, and denoiser belong to the revival stack. The
Lazara core itself is a single-pass color effect; it owns no frame-history or
capture/reapply textures.

## Gallery

### Lead comparison

User-supplied scene with a hard 50/50 center split.

![Lazara split comparison: unenhanced on the left and enhanced on the right](docs/images/lazara-lead-split-comparison.png)

**Left:** Unenhanced. **Right:** Enhanced.

### Effects comparison

User-supplied comparison of the same scene with a hard 50/50 center split.

![Lazara split comparison: no effect on the left and effects enabled on the right](docs/images/lazara-split-comparison.png)

**Left:** No effect. **Right:** Effects enabled.

### Enhancement comparison

Second user-supplied scene with a hard 50/50 center split.

![Lazara split comparison: original on the left and enhanced on the right](docs/images/lazara-field-split-comparison.png)

**Left:** Original. **Right:** Enhanced.

## What it does

- identifies muted, locally flat regions without relying on a fixed color;
- combines all four nearby chromatic samples through order-independent weights
  based on brightness and chromatic distance;
- suppresses palette authority as weighted local colors become dispersed,
  rather than allowing sample order to choose a direction;
- recognizes analogous, complementary, triadic and split-complement color
  relationships;
- strengthens an observed hue or gently migrates a weak non-neutral hue toward
  accepted local evidence;
- projects fully neutral source pixels back onto the neutral axis after all
  recovery, degradation and chromatic-split work;
- can return highly saturated source pixels unchanged at a user-selected
  HSV-style purity threshold;
- can independently return low-purity source colors, dark luma ranges, and
  light luma ranges unchanged;
- protects bright highlights;
- reduces luma drift during saturation recovery after tone shaping;
- limits out-of-range chroma against explicit luma-centered channel headroom;
- limits chromatic separation to admitted muddy regions;
- can add optional bounded output dithering for normalized SDR output;
- exposes the masks and evidence used by the decision.

## Processing path

`OCCULT_lazara` uses the current image and four immediate color neighbors.
It weights nearby chromatic evidence by brightness agreement and an additional
chromatic-boundary guard, then builds a weighted four-neighbor palette mean.
Weighted color dispersion reduces the authority of conflicting neighborhoods
without selecting a winner by left/right/up/down evaluation order. Local
contrast, muted-region admission, harmony support, vibrancy, and permitted hue
migration are derived from that context.
Harmony changes recovery strength; the separate `Muted Hue Migration` control
allows a weak non-neutral hue to move toward the accepted local aggregate.

```text
Current image + four neighbors
  -> local palette, contrast, admission and protection
  -> Recover Color: tone shaping, observed-hue recovery,
       optional muddy-region chromatic split
     OR Degrade Color: blend source RGB toward source luma
  -> Final Composite or selected diagnostic view
```

Recovery includes tone contrast, partial luma restoration, optional manual
temperature bias, and luma-centered gamut limiting. It therefore does not
promise exact preservation of the original frame's brightness. Degradation
instead blends the source toward its own luma and bypasses the revival and
chromatic-split branches. `Enable lazara = Off` and `Color Strength = 0`
return the sampled source. A final neutral-axis projection prevents an
achromatic source pixel from acquiring chroma even when artistic or split
branches produce a colored candidate. Highlight protection is applied once at
the final effect blend rather than being compounded through intermediate masks.
When `Pure Color Protect Threshold (%)` is nonzero, source pixels at or above
that RGB saturation threshold receive zero effect and dither authority.
`Color Variance Protect Threshold (%)` protects the opposite, low-purity side.
`Dark Range Protect (%)` protects luma from zero through the selected
percentage, while `Light Range Protect (%)` protects the selected percentage
downward from white. Full protection returns the sampled RGB. All four
percentage controls have 0.1 percentage-point buttons and default to off.
Each protection has an independent feather width, also adjustable in 0.1%
increments. A zero feather retains the hard gate. Pure-color and light
protection fade in below their thresholds; color-variance and dark protection
fade out above theirs. The fully protected side still returns the exact source.
Sampled SDR black and white are also held exactly, including with dithering enabled.

The compatibility path is explicitly scoped to normalized SDR backbuffer RGB.
No transfer function or HDR color-space contract is inferred. `Output Dither`
is optional, defaults to zero, and is bounded below one 8-bit code value.

`View = Color Result` shows the selected final color result without output
dither. `Final Composite` includes
the recovery mode's final split blend and limiting. Diagnostic exposure,
gamma, and visibility processing apply only to non-final views.

## Recovery and degradation

`Invert Color Recovery` is a production control, not a debug display filter.

| Mode | Behavior |
|---|---|
| `Recover Color` | Runs Lazara's source-derived tone, saturation, harmony and optional chromatic-split reconstruction. This is the default. |
| `Degrade Color` | Bypasses color revival and chromatic-split sampling, then moves RGB toward source luma to remove chroma while preserving brightness structure. |

The separate `Debug Visibility Mode > Invert` option only changes how
non-final diagnostic views are displayed.

## Installation

1. Download or clone this repository.
2. Merge its `reshade-shaders` directory into the ReShade installation beside
   the existing `reshade-shaders` directory.
3. Keep `Shaders/rm/effects` and `Shaders/rm/header` in their current relative
   positions.
4. Ensure ReShade's effect search path includes
   `.\reshade-shaders\Shaders\**`.
5. Reload ReShade and enable `OCCULT lazara`.

The repository includes the `ReShade.fxh` used by the local preprocessing
check. Back up an existing copy before replacing it, and keep a newer
installation-provided copy when required by the installed ReShade version.

## Main controls

These are shader defaults. Loading a preset can override them; the revival
package uses its own saved settings.

| Control | Shader default | Purpose |
|---|---:|---|
| Enable lazara | On | Master effect switch. |
| Invert Color Recovery | Recover Color | Selects reconstruction or intentional degradation. |
| Color Strength | 1.45 | Overall source-derived color invigoration. |
| Muted Color Lift | 1.75 | Additional recovery for present but washed-out color. |
| Dominant Hue Vibrancy | 1.65 | Strengthens saturation from observed hue evidence with partial luma restoration. |
| Muted Hue Migration | 0.20 | Allows bounded movement of weak non-neutral color toward accepted local evidence. |
| Tone Contrast | 1.14 | Shapes flat tone before color reconstruction. |
| Manual Temperature Bias | 0.00 | Optional artistic warm or cool override; zero is evidence-only. |
| Harmony Boost | 1.55 | Strengthens supported local color relationships. |
| Harmony Guidance | 0.24 | Controls how strongly harmony guides recovery strength. |
| Harmony Tolerance | 0.09 | Width of the accepted color-relationship bands. |
| Highlight Protect | 0.60 | Reduces reconstruction in bright highlights. |
| Output Dither | 0.00 | Optional bounded spatial dither for the final normalized SDR result. |
| Pure Color Protect Threshold (%) | 0.00 | Optional HSV-style source-saturation threshold; qualifying pixels return the source exactly. Zero disables it. |
| Pure Color Feather (%) | 0.00 | Fades protection in below the pure-color threshold. |
| Color Variance Protect Threshold (%) | 0.00 | Protects source saturation at or below the chosen percentage—the low-purity opposite of pure-color protection. |
| Color Variance Feather (%) | 0.00 | Fades low-purity protection out above its threshold. |
| Dark Range Protect (%) | 0.00 | Protects luma from black through the selected percentage. |
| Dark Range Feather (%) | 0.00 | Fades dark protection out above its protected range. |
| Light Range Protect (%) | 0.00 | Protects the selected percentage of luma downward from white. |
| Light Range Feather (%) | 0.00 | Fades light protection in below its protected range. |

Mud targeting and chromatic-split controls are available for narrower tuning.
`View` exposes the selected color result, masks, local palette, harmony support,
vibrancy drive, hue migration, each source-protection mask and their combined
mask. The debug visibility controls affect those diagnostic views only.

## Repository layout

```text
reshade-shaders/
  Shaders/
    ReShade.fxh
    rm/
      effects/OCCULT_lazara.fx
      header/*.fxh
docs/
  images/
  VALIDATION.md
MANIFEST.sha256
```

[`OCCULT_lazara.fx`](reshade-shaders/Shaders/rm/effects/OCCULT_lazara.fx) is
the effect entry point. The header directory is the complete transitive include
closure required by that source.

## Validation status

The following checks are recorded from earlier implementation/package work;
this README refresh does not rerun or promote them:

- complete include-graph resolution;
- package path and duplicate-entry checks;
- SHA-256 verification;
- balanced source delimiters and control wiring checks;
- 24 representative degradation-mode color-model cases with non-increasing
  chroma and preserved weighted luma;
- package-only preprocessing against the bundled header tree.

The 4 December 2026 correction additionally records:

- 9/9 deterministic source/model checks passing for gamut headroom, chromatic
  boundary weighting, equal-evidence ambiguity, zero-strength identity,
  one-time highlight protection, bounded optional dithering, sample-site
  budget, required source contracts, and balanced delimiters;
- complete include preprocessing through DXC with the bundled header tree;
- unchanged physical color-sample-site count: eight.

The invariant upgrade on the same date additionally records:

- 12/12 deterministic source/model checks passing;
- all 24 red/red/blue/blue positional permutations producing one symmetric
  result with conflicting authority suppressed;
- all 24 permutations of an unequal four-color field producing one result;
- exact neutral-axis output for five previously discriminating gray cases;
- exact source return at and above the optional pure-color threshold, with the
  option disabled by default;
- unchanged single-pass and eight-site sampling structure.

The 5 December 2026 protection extension additionally records:

- 14/14 deterministic source/model checks passing;
- low-purity color-variance protection with fractional threshold coverage;
- dark and light luma range protection at fractional boundaries;
- 0.1% UI granularity for all four percentage protections;
- exact source and zero-dither authority whenever any protection matches.

The local feathering and endpoint audit records:

- 17/17 deterministic source and model checks passing;
- independent feather widths for all four source-protection masks;
- exact 50% protection at the midpoint of each tested feather band;
- zero-feather compatibility with the previous hard thresholds;
- 0.1 percentage-point feather buttons and disabled defaults;
- black and white source-return wiring and full-purity coverage across all 255
  nonzero 8-bit red levels;
- offline Direct3D 11 vertex and pixel shader compilation through ReShade FX 6.8.0;
- offscreen Direct3D 11 software-rendered regression checks for exact returns,
  the four feather bands, dithering, and palette order.

Still required for promotion:

- in-application ReShade loading and log review;
- visual comparison across saturated, muted, neutral, highlight and skin/earth
  scenes;
- confirmation that switching back to recovery restores the prior result.

The 27 November 2026 documentation review checked the current control labels
and defaults, processing branches, package preset, dependency lock, and core
shader identity. It did not run a new ReShade compilation, GPU performance
measurement, or visual acceptance session.

The detailed evidence and stop conditions are recorded in
[`docs/VALIDATION.md`](docs/VALIDATION.md). The current correction inventory,
claim ledger, rollback and limits are in
[`docs/LAZARA_CORRECTION_2026-12-04.md`](docs/LAZARA_CORRECTION_2026-12-04.md).

## Work on Lazara

Start in [OCCULT_lazara.fx](reshade-shaders/Shaders/rm/effects/OCCULT_lazara.fx):
the controls and effect implementation live together. Trace a proposed change
through the recovery/degradation decision, local color evidence, neutral and
highlight protection, diagnostic view, and final composite.

| Area | Starting point |
|---|---|
| Effect controls and processing | [OCCULT_lazara.fx](reshade-shaders/Shaders/rm/effects/OCCULT_lazara.fx) |
| Shared effect dependencies | [Header directory](reshade-shaders/Shaders/rm/header/) |
| Diagnostic visibility | [MIXSR_API_DebugVisibility.fxh](reshade-shaders/Shaders/rm/header/MIXSR_API_DebugVisibility.fxh) |
| Recorded checks and live stop conditions | [docs/VALIDATION.md](docs/VALIDATION.md) |
| Supplied comparison provenance | [Image notes](docs/images/README.md) |
| File identity | [MANIFEST.sha256](MANIFEST.sha256) |

Keep recovery and deliberate degradation independently inspectable. When
reporting a change, state the mode and diagnostic view, the expected result,
and the observed result. Preserve the existing validation boundary until the
effect has compiled and been compared in an actual ReShade session.

## License status

No project-wide license has been assigned yet. The bundled `ReShade.fxh`
retains its own `SPDX-License-Identifier: CC0-1.0` declaration.
