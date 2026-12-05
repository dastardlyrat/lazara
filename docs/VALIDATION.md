# Lazara Source-Derived Color-Theory Recovery

- **Date:** 2026-07-23
- **Updated:** 2026-12-05
- **Artifact:** `reshade-shaders/Shaders/rm/effects/OCCULT_lazara.fx`
- **State:** Local feathering revision, with source checks and offline
  ReShade FX compilation passed. In-application loading and visual validation
  remain pending.

## Requested behavior

Color recovery must not liven an image by preferring a fixed hue family such as
green. It should decide recovery strength from the colors already present and
their color-theory relationship to the nearby image palette.

## 2026-12-04 comparative-assessment corrections

The current correction responds to the preliminary weaknesses recorded in the
Ethical & Intellectual Theory ReShade outreach assessment without treating the
assessment as independent attestation.

- palette weights now include a chromatic-distance boundary guard in addition
  to luma agreement;
- equally weighted but chromatically conflicting strongest candidates suppress
  local palette authority instead of inheriting left/right/up/down order;
- output limiting computes positive and negative channel headroom around the
  current luma and scales chroma into that headroom;
- `Color Strength = 0` is a true final identity in both recovery and
  degradation modes, including a zero dither amplitude;
- highlight protection is applied once at the final source/result blend;
- optional final-output dithering is available and defaults to zero;
- the shader states its normalized-SDR compatibility boundary rather than
  implying an unverified transfer-function or HDR contract.

The chromatic boundary guard is not a material classifier. Without an admitted
depth, normal, segmentation, or material input, same-luma/similar-color
surfaces can remain indistinguishable. HDR processing, colorimetric accuracy,
GPU cost and visual benefit remain unresolved.

## 2026-12-04 invariant upgrade

A second discriminator found that the initial strongest/runner-up correction
did not cover four-way equal evidence: red/red/blue/blue could still select the
color occupying the first pair of sample positions. A separate CPU
transcription of the current defaults showed that the soft neutral guard could
leave measurable red chroma on uniform gray inputs.

The upgrade therefore:

- replaces strongest/runner-up selection with a weighted mean of all four
  cardinal neighbors;
- computes weighted RGB dispersion and reduces palette authority as the local
  candidates disagree;
- applies an explicit final neutral-axis projection after the recovery,
  degradation and chromatic-split branches;
- adds an optional source-purity threshold that gives qualifying pixels zero
  effect and dither authority;
- preserves the existing four-neighbor context, single pass, prior controls
  and eight physical color-load sites.

The expanded deterministic suite passes 12/12 checks. It includes all 24
positional permutations of a red/red/blue/blue equal-evidence field, all 24
permutations of an unequal weighted field, and five uniform-gray cases that
failed the earlier soft-guard model. It also checks the pure-color threshold at
disabled, below-threshold, boundary and fully saturated values, including exact
source return. These are source/model checks, not a live ReShade compile or
visual result.

## 2026-12-05 color-variance and tonal protection

Three opt-in source-return masks extend the pure-color protection:

- `Color Variance Protect Threshold (%)` protects source colors at or below the
  selected HSV-style saturation percentage. This is the low-purity side of the
  same source RGB measure used by pure-color protection; it is not a claim of
  spectral or perceptual color purity.
- `Dark Range Protect (%)` protects normalized SDR source luma from black
  through the selected percentage.
- `Light Range Protect (%)` protects the selected normalized SDR source-luma
  percentage downward from white.

All four percentage controls use 0.1% UI increments and default to zero/off.
Their masks combine by maximum. Any match sets final effect and dither authority
to zero, so the sampled source is returned exactly. Separate diagnostic views
show pure color, color variance, dark, light and combined protection.

The protection extension passed 14/14 checks. Cases cover disabled,
inside, outside, fractional and boundary behavior for low-purity and tonal
protection, plus combined zero authority. These checks do not establish
perceptual threshold quality or live ReShade behavior.

## 2026-12-05 protection feathering

Each source-protection mask now has an independent optional feather width:

- pure-color protection fades from zero at `threshold - feather` to full at the
  pure-color threshold;
- color-variance protection remains full through its low-purity threshold and
  fades to zero at `threshold + feather`;
- dark protection remains full through its protected range and fades to zero
  above that range;
- light protection fades from zero below its protected range to full at the
  light-range threshold.

Feather controls use percentage units, 0.1% UI increments, a 25% maximum and a
zero default. Zero retains the previous hard-gate behavior. Partially protected
pixels proportionally reduce both effect authority and dither amplitude; fully
protected pixels still return the source exactly.

The feathering extension originally passed 15/15 checks. Four modeled
midpoints each produce 0.5 protection for a 10 percentage-point feather band.
In-application gradient comparisons remain open.

## 2026-12-05 endpoint and compiler audit

The recovery math could slightly darken sampled white. A float32 model also
returned 0.99999994 for the previous purity calculation at RGB `(7/255, 0, 0)`.
The final output now returns sampled black and white directly, and returns the
sampled RGB before dithering whenever effect authority is zero. The purity
calculation yields 1.0 for a zero minimum channel and a nonzero peak above the
existing near-black floor.

`python -B tools/test_lazara_correction.py` passed 17/17 checks. The audit
covered the exact-return wiring, all 255 nonzero 8-bit red levels, and the full,
midpoint, clipped, and disabled feather regions in the numerical model.

ReShade FX 6.8.0, built from [upstream commit 18deaa5][reshade-fxc-source],
compiled the local vertex and pixel entries to Direct3D 11 DXBC in Shader
Model 5.0 at 1920 × 1080. Both exited 0 with no diagnostics. From the
repository root, run the upstream-built `fxc.exe` with the following
arguments, using each of `F__PostProcessVS` and `F__OCCULT_RM_67_PS` as the entry
and a separate output path for each.

```text
--dxbc --shader-model 50 -E <entry> -I reshade-shaders/Shaders -D __RENDERER__=0xb000 --width 1920 --height 1080 -Fo <output.cso> reshade-shaders/Shaders/rm/effects/OCCULT_lazara.fx
```

[reshade-fxc-source]: https://github.com/crosire/reshade/tree/18deaa52de0c425a78b329e9cb3c497281cd00ec

### Direct3D 11 offscreen color fixtures

The compiled vertex and pixel stages rendered a 32 × 16 linear-sampled SDR
fixture on the Direct3D 11 WARP software device. Readback uses a floating-point
render target to distinguish shader output from display quantization.

- Sampled black, white, zero-strength RGB and 100%-pure dark red were bit-exact
  in both modes with dither enabled. Five gray inputs held the neutral axis.
- Each of the four feathers showed 0.5 protection at the midpoint. Effect
  and nonzero dither contributions were halved within 0.000002 per channel.
  Fully protected samples returned the exact source RGB.
- All 24 arrangements of a nontrivial four-color neighborhood yielded the
  same palette within 0.000002 per channel.

To reproduce, build the upstream ReShade FX compiler linked above. In an x64
Visual Studio Developer Command Prompt at the repository root, replace
`C:\path\to\reshade\fxc.exe` below with the path to that compiler. The fixture
and compiled shader output go into a temporary test directory.

```bat
set "lazara_fixture_dir=%TEMP%\lazara-d3d11-fixture"
if not exist "%lazara_fixture_dir%" mkdir "%lazara_fixture_dir%"
set "lazara_source=reshade-shaders\Shaders\rm\effects\OCCULT_lazara.fx"
"C:\path\to\reshade\fxc.exe" --dxbc --shader-model 50 -E F__PostProcessVS -I reshade-shaders\Shaders -D __RENDERER__=0xb000 --width 32 --height 16 -Fo "%lazara_fixture_dir%\vertex.cso" "%lazara_source%"
"C:\path\to\reshade\fxc.exe" --dxbc --shader-model 50 -E F__OCCULT_RM_67_PS -I reshade-shaders\Shaders -D __RENDERER__=0xb000 --width 32 --height 16 -Fo "%lazara_fixture_dir%\pixel.cso" "%lazara_source%"
cl /nologo /W4 /WX /EHsc /std:c++17 /Fo:"%lazara_fixture_dir%\fixture.obj" /Fe:"%lazara_fixture_dir%\fixture.exe" tools\test_lazara_d3d11.cpp /link d3d11.lib d3dcompiler.lib
"%lazara_fixture_dir%\fixture.exe" "%lazara_fixture_dir%\vertex.cso" "%lazara_fixture_dir%\pixel.cso" "%lazara_source%"
```

Game loading, visual evaluation, and hardware GPU benchmarks remain separate
checks.

## Previous behavior

The previous implementation explicitly:

- favored fixed green, cyan, blue, and violet hue sectors;
- reduced recovery for red and brown families;
- exposed `Live Scheme Boost`, `Scheme Pull`, and `Scheme Hue Width` controls
  around that fixed palette.

That behavior was present in the earlier implementation used as the comparison
baseline. The retained baseline copies were not modified. Private working-copy
identifiers and historical source hashes are omitted from this public report.

## Current behavior

The effect now:

1. samples the four immediate color neighbors;
2. reduces cross-boundary influence using luma and RGB agreement;
3. weights palette evidence by existing chroma;
4. aggregates the four weighted neighbors and reduces palette confidence as
   their colors diverge;
5. compares the source hue to that palette;
6. recognizes analogous, complementary, triadic, and split-complement
   relationships;
7. uses harmony to vary recovery strength;
8. allows weak existing source hue to move within the separate hue-migration
   control's bounds;
9. guards neutral surfaces from receiving a hue;
10. gives the main and chromatic-split branches the same source-derived harmony
    decision.

No automatic green, cyan, blue, violet, red, brown, warm, or cool family is
preferred.

## 2026-07-25 vibrancy revision

The recovery is now deliberately stronger while retaining the source-evidence
boundary:

1. source and accepted local palette colors receive hue-evidence scores;
2. the stronger observed hue family supplies the vibrancy authority;
3. a strong source hue remains unchanged and is intensified in place;
4. a weak but non-neutral source hue may migrate slightly toward a stronger
   accepted neighboring hue;
5. hue migration follows the shortest circular hue path;
6. fully neutral pixels receive zero hue migration;
7. saturation moves toward a higher target derived from dominant hue evidence
   and harmony support;
8. the recovered RGB result is pulled back toward the pre-recovery luma;
9. muddy regions retain recovery when real source or local chromatic authority
   exists;
10. the chromatic-split branch receives only thirty-five percent of the main
    vibrancy drive and cannot choose the winning hue.

Green is therefore favored only when green is the strongest observed source or
accepted local hue. The same rule applies symmetrically to red, amber, blue,
violet, cyan, and other hue families.

## 2026-10-27 inverted degradation mode

The effect now exposes `Invert Color Recovery` as a production control.
This is separate from the existing diagnostic-only `Invert` visibility mode.

- `Recover Color` is the default and preserves the existing reconstruction;
- `Degrade Color` bypasses the revival reconstruction rather than merely
  suppressing its final blend;
- degradation moves RGB toward source luma, removing chroma without changing
  the intended luma;
- admitted recovery, harmony, and vibrancy evidence increase the degradation
  amount, while a nonzero baseline makes the switch visibly effective across
  colored regions;
- highlight protection is retained as a partial guard, not a full bypass;
- the chromatic-split branch is not entered in degradation mode, so it cannot
  reintroduce colored fringes or its two offset texture reads;
- the former `Revived Color` view is now labeled `Color Result` and displays
  the historical pre-split revival candidate in recovery mode or the degradation
  candidate in degradation mode.

The switch defaults to recovery so existing presets retain their prior output.
This section records the implementation present in the published source; live
ReShade compile and visual acceptance remain pending.

## Control changes

Preset-facing shader symbols remain unchanged for compatibility, but their UI
purpose is corrected:

- `Live Scheme Boost` → `Harmony Boost`
- `Scheme Pull` → `Harmony Guidance`
- `Scheme Hue Width` → `Harmony Tolerance`
- `Warmth` → `Manual Temperature Bias`

New controls:

- `Invert Color Recovery`
  - selects normal source-derived recovery or intentional luma-preserving color
    degradation;
- `Dominant Hue Vibrancy`
  - controls movement toward the stronger luma-preserving saturation target;
- `Muted Hue Migration`
  - bounds how far weak but non-neutral color may move toward the strongest
    accepted local hue.

`Manual Temperature Bias` remains an explicit artistic override and defaults to
zero. At zero, automatic recovery is entirely source- and harmony-derived.

## Debug additions

The `View` selector adds:

- `Local Palette`
  - displays the weighted local aggregate used for the decision;
- `Harmony Support`
  - grayscale evidence showing where a recognized color relationship is
    strengthening recovery;
- `Vibrancy Drive`
  - grayscale evidence showing the dominance-aware saturation drive;
- `Hue Migration`
  - grayscale evidence showing where a weak source hue is allowed to move
    toward the accepted local hue.

## Static validation

Passed:

- fixed hue-sector promotion functions and constants removed;
- red/brown penalty and earth-bias functions removed;
- source hue remains the recovered HSV hue;
- local palette and harmony helpers have resolved call sites;
- local palette aggregation is invariant under all tested four-candidate
  permutations;
- the final production color passes through the neutral-axis invariant after
  recovery, degradation and chromatic splitting;
- absolute-hue rotation checks return identical support for the same analogous,
  triadic, split-complement, and complementary offsets across the hue wheel;
- dominance checks preserve green, red, and blue source families independently;
- neutral gray receives zero hue migration even beside a chromatic neighbor;
- weak non-neutral color migrates only partially toward stronger local evidence;
- `Invert Color Recovery` exists once, defaults to recovery, and controls the
  production path rather than the diagnostic post-process;
- degradation mode bypasses both `OCCULT_RM_67_Revive` calls and the
  chromatic-split texture reads;
- the degradation helper performs no texture reads;
- the source still contains eight physical `OCCULT_RM_LoadColor` call sites,
  so the feature adds no sampling site;
- a representative red, green, blue, cyan, skin/earth, and neutral model test
  reduces or preserves chroma for both zero and full evidence;
- that model test preserves weighted source luma to numerical tolerance;
- the complete include tree preprocesses without an error through DXC using
  the supplied ReShade header and a ReShade 6.0 version define;
- opening and closing brace counts match;
- opening and closing parenthesis counts match;
- retained baseline source copies remain unchanged.

Published effect SHA-256:

`4FE2A7052AD4CBFB3DE94BA179803A94AAAF0C4D0EE4AE12944BA6E9F8FB4DD9`

That hash identifies the prior published implementation. The 4 December 2026
working correction has SHA-256:

`FCD17D81FA5CF9F0438AA6B0039391419B8AF090A036BDEF0ABD72A016E3C593`

Correction validation passed 9/9 deterministic checks in
`tools/test_lazara_correction.py`, and the complete include tree preprocessed
through DXC using `__RESHADE__=60000`. These are local source/model and
preprocessor results, not live ReShade compilation or visual proof.

## Validation boundary

The local Direct3D 11 bytecode compile covers the pinned compiler and settings
above. In-application loading, controlled visual comparisons, GPU timing, and
transfer-function or HDR qualification remain open.

## Tight live test order

1. Compile `OCCULT_lazara.fx`.
   - Stop and record the first hard error or warning cluster.
2. Set `Manual Temperature Bias = 0`.
   - Set `Output Dither = 0` for direct before/after comparisons.
   - Confirm `Color Strength = 0` is visually identical to the source before
     assessing nonzero strengths.
3. View `Local Palette`.
   - It should follow nearby scene colors rather than settling on one global
     hue.
   - At a symmetric boundary with conflicting equal evidence, authority should
     fall toward the source rather than choosing a screen direction.
4. View `Harmony Support`.
   - It should be selective and grayscale.
   - A full white frame means the tolerance or palette evidence is too broad.
   - A full black frame means nearby chroma evidence is absent or too weak.
5. View `Vibrancy Drive`.
   - colored objects and accepted muted-color regions should be visibly active;
   - neutral surfaces may remain dark.
6. View `Hue Migration`.
   - should be sparse;
   - strong existing hues and neutral surfaces should remain dark;
   - only weak non-neutral colors beside stronger accepted palette evidence
     should become visible.
7. Leave `Invert Color Recovery = Recover Color` and view `Color Result`.
   - Existing colored objects should retain their hue identity.
   - Neutral walls, fog, metal, and gray UI surfaces must not become green or
     any other assigned hue.
8. View `Mud Mask`.
   - It should continue to identify muted, locally flat midtones.
9. View `Chromatic Split Only`.
   - It should remain an edge/channel accent and must not change the harmony
     decision.
10. Return to `Final Composite`.
   - Compare red, green, blue, yellow, cyan, magenta, skin/earth, and neutral
     surfaces.
   - No hue family should receive a systematic advantage unrelated to the local
     palette.
   - Bright-highlight attenuation should not show the compounded falloff of the
     prior implementation.
   - Enable `Output Dither` only after the undithered comparison; inspect smooth
     gradients at native resolution.
11. Set `Invert Color Recovery = Degrade Color` and compare `Color Result` with
    `Final Composite`.
    - Both views should show the same intentional chroma loss.
    - Scene brightness structure should remain stable.
    - Colored fringes from `Chromatic Split Only` should disappear.
    - Switching back to `Recover Color` should restore the prior Lazara result.

## Stop conditions

Stop and log before tuning if:

- the effect does not compile;
- warning `X4000` appears on a changed helper;
- neutral surfaces acquire a consistent hue;
- `Local Palette` becomes globally uniform without matching the scene;
- `Harmony Support` is full-frame white;
- an existing source hue visibly rotates;
- the chromatic-split branch changes which colors are promoted;
- degradation mode increases chroma, changes scene brightness structure, or
  leaves colored split fringes active.
- `Color Strength = 0` differs from the source;
- equal conflicting palette evidence consistently favors a screen direction;
- gamut limiting introduces a visible luma step or hue inversion;
- dithering produces visible fixed-pattern structure or exceeds the intended
  sub-code-value amplitude.
