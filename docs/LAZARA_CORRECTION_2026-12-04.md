# Lazara Comparative-Assessment Correction

Date: 2026-12-04  
Status: generated working correction; local deterministic checks and include
preprocessing pass; live ReShade compile, GPU measurement and visual acceptance
remain pending.

## Asserted scope

Correct the bounded implementation weaknesses identified by the current
`alia-june/ethical-and-intellectual-theory` ReShade outreach assessment while
preserving Lazara's source-derived, single-pass design and the existing
eight-site color-sampling budget.

No external repository was modified. The historical local `main` branch was
preserved after the public repository's history rewrite. Work is isolated on
`fix/lazara-assessment-20261204` from current online `main`.

## Source inventory

| Identifier | Location | Type | Version/status | Authority | Accessibility | Integrity | Relevance |
|---|---|---|---|---|---|---|---|
| EIT Lazara assessment | `alia-june/ethical-and-intellectual-theory/outreach/reshade/LAZARA_COMPARATIVE_ASSESSMENT.md` | Public research document | commit `7cdbca9815e6823e47012203435b202e657cd855` | Current external project source; preliminary assessment | Readable | GitHub revision and path | Names the weaknesses and expressly withholds superiority, efficiency and colorimetric claims. |
| EIT ReShade alternatives | `alia-june/ethical-and-intellectual-theory/outreach/reshade/ALTERNATIVES.md` | Public research guidance | commit `7cdbca9815e6823e47012203435b202e657cd855` | Current external project source | Readable | GitHub revision and path | Requires compiler diagnostics, deterministic references, controlled scenes and GPU measurements for their respective claims. |
| Lazara base | `dastardlyrat/lazara` | Git repository | `main` commit `797b802f6addfa3d12f387f581491f675d93aeb9` | Current project source | Readable and locally editable | Git commit | Active repository baseline. |
| Lazara shader base | `reshade-shaders/Shaders/rm/effects/OCCULT_lazara.fx` | ReShade FX source | Git blob `4ca5488cc80828315fc4aec176ef1690aabb60da` | Current project source | Readable | prior SHA-256 `4FE2A705...FB4DD9` | Exact implementation assessed and corrected. |
| Correction shader | same path on `fix/lazara-assessment-20261204` | Generated implementation | working tree | Generated synthesis | Readable | SHA-256 `FCD17D81FA5CF9F0438AA6B0039391419B8AF090A036BDEF0ABD72A016E3C593` | Candidate correction under validation. |

## Extracted source facts

The assessment identifies neutral preservation, gamut management, equal-weight
directional bias, material-boundary leakage, zero-strength semantics,
compounded highlight protection, missing color-space/HDR contract and absent
dithering as weaknesses requiring correction or qualification.

The shader is a single-pass effect using the current color sample plus four
immediate neighbors. It has no admitted material, normal or segmentation input.
The current implementation and correction both contain eight physical
`OCCULT_RM_LoadColor` call sites.

## Correction coverage

| Assessment item | Disposition | Implemented change or boundary |
|---|---|---|
| Neutral preservation | Corrected within current evidence | Stronger neutral guard retained; zero master strength returns the source exactly. Live neutral-scene proof remains pending. |
| Gamut management | Corrected structurally | Luma-centered positive/negative channel headroom scales chroma before final saturation. |
| Equal-weight directional bias | Corrected structurally | Conflicting strongest/runner-up evidence suppresses palette authority; candidate ordering no longer selects red versus blue in the retained symmetric model. |
| Boundary integrity | Reduced, not solved | Chromatic distance now joins luma agreement. True material separation is unknown without additional inputs. |
| Zero-strength semantics | Corrected | `Color Strength` is the final master blend; zero also forces dither amplitude to zero. |
| Compounded highlight protection | Corrected structurally | Highlight authority occurs once at the final source/result blend. |
| Color-space/HDR handling | Qualified, not solved | Source explicitly declares normalized SDR compatibility; no transfer function or HDR behavior is invented. |
| Quantization | Corrected as an option | Bounded spatial output dither added, disabled by default for compatibility. |

## Validation

### Deterministic model/source checks

Command:

```powershell
python .\tools\test_lazara_correction.py
```

Result: **PASS — 9/9**.

Covered claims:

1. required correction contracts are present;
2. four out-of-range model colors are returned to `[0,1]` while retaining
   weighted luma at the tested hard-limit cases;
3. chromatically distant same-scene evidence receives less boundary authority;
4. equal red/blue evidence is rejected consistently under reversed ordering;
5. zero master strength returns the exact source and zero dither amplitude;
6. highlight protection has one production application;
7. output dither defaults to zero and remains below one 8-bit code value;
8. physical color sample call sites remain eight;
9. braces and parentheses balance.

### Include preprocessing

Command:

```powershell
dxc.exe -P -Fi <temporary-output> -D __RESHADE__=60000 `
  -I .\reshade-shaders\Shaders `
  .\reshade-shaders\Shaders\rm\effects\OCCULT_lazara.fx
```

Result: **PASS — exit 0, no diagnostics**.

This proves include and preprocessing closure only. DXC preprocessing is not the
ReShade FX parser/compiler and does not establish runtime behavior.

## Three Magi and risk gate

- **Melchior / structure:** PASS for the working correction. Source identity,
  control semantics, ambiguity handling, provenance and rollback are explicit.
- **Caspar / execution:** LOCAL PASS only. Work remains single pass, sampling
  sites stay at eight, deterministic checks pass and preprocessing closes.
  Actual GPU cost and live ReShade compilation are unknown.
- **Balthazar / meaning:** OPEN. The implementation no longer exceeds its SDR
  and material-boundary evidence, but visual benefit and colorimetric accuracy
  have not been established.
- **Heart:** OPEN / not admitted for release. Static correction may proceed to
  live compile and controlled visual discrimination; it is not promoted.

Risk class: **Normal**. The primary route is the current fix branch. Rollback is
the unchanged online base at `797b802` / shader blob `4ca5488c`.

## Recovery and rollback

Known-good baseline for repository identity is online `main` at `797b802`.
The previous shader bytes remain available in Git and are not edited in place
on that branch. To abandon the correction, discard only the fix branch or
restore the shader from the recorded base blob, then rerun manifest validation.

Rollback is unsafe after any unrecorded live tuning or package publication;
capture those changes and evidence first.

## Remaining acceptance work

1. Compile in an actual ReShade installation and preserve the complete first
   warning/error cluster.
2. Verify zero-strength identity and symmetric-boundary behavior in controlled
   scenes.
3. Compare neutral, highlight, saturated, muted, skin/earth and smooth-gradient
   regions with dither disabled, then enabled.
4. Measure GPU timing and variance on named hardware and workloads.
5. Decide whether the SDR-only contract is sufficient or a separately designed
   transfer/HDR profile is required.
