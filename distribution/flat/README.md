# Lazara Flat Driver — LFD-01

A single-file distribution of OCCULT Lazara, generated from the authoritative modular shader.
It provides the same effect and defaults without needing a custom header directory.

## Install

1. [Download OCCULT_lazara.fx](https://raw.githubusercontent.com/dastardlyrat/lazara/main/distribution/flat/OCCULT_lazara.fx).
2. Back up any prior Lazara installation and preset. Move the original modular
   `OCCULT_lazara.fx` outside all ReShade effect search paths (leave shared headers used by other effects alone).
3. Place the downloaded effect directly in `reshade-shaders/Shaders/`.
   Keep the installation's version-appropriate standard `ReShade.fxh`.
4. Ensure the Shaders folder is included in ReShade's effect search paths and reload effects.
5. Enable `OCCULT_lazara`. If compilation fails, inspect ReShade's error log and report the ReShade version,
   graphics API, relevant search paths and error. Revert to your backup if needed.

Do not install both editions at the same time. The effect is not a new rendering algorithm;
it preserves the existing modular shader's normalized-SDR compatibility scope.

## Provenance and qualification

- Canonical source: [pinned modular revision](https://github.com/dastardlyrat/lazara/tree/babf4c874ca71413b1b44f92112ff04d0b9d1544).
- 27 unique custom headers expanded at 127 include occurrences; guards and original effect body preserved.
- The only remaining external include is the standard `ReShade.fxh`.
- 88/88 static checks passed using GNU CPP, including exact byte parity and matching macro state
  in 33 preprocessing configurations; isolated layout and negative mutations tested.
- The operator reported a successful live ReShade compilation and authorized publication on 23 December 2026.
  The public artifact differs from that privately tested artifact only in two banner comment lines.
- No independent ReShade compilation transcript, screenshots proving visual equivalence, GPU benchmark,
  or exhaustive compatibility claim is asserted.
- License status is unchanged from the parent project. No project-wide license has been assigned.

The source lock, [build receipt](evidence/BUILD.json), and [static validation receipt](evidence/VALIDATION.json)
record the exact published build. The latter deliberately labels the tool's own runtime execution NOT_RUN,
which is distinct from the operator-reported live compile.

## Reproduce

From a checkout of this repository, with Python 3.9+ and GNU CPP available:

```sh
python3 distribution/flat/tools/flatten.py
python3 distribution/flat/tools/validate.py
```

The generator rejects source identity mismatches; if the modular source changes, update the lock deliberately,
regenerate the flat edition, and requalify before publishing a new revision. Do not hand-edit the derived shader.

Thanks to the ReShade user who reported the installation issue and provided a working flat-layout workaround.
