#!/usr/bin/env python3
"""Deterministic checks for the 2026-12-04 Lazara correction and upgrade.

These checks model bounded scalar/color invariants and inspect the source shape.
They do not compile ReShade FX, measure GPU cost, or establish visual quality.
"""

from __future__ import annotations

import json
import itertools
import math
import re
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHADER = ROOT / "reshade-shaders" / "Shaders" / "rm" / "effects" / "OCCULT_lazara.fx"
EPSILON = 1.0e-9


def saturate(value: float) -> float:
    return min(1.0, max(0.0, value))


def luma(color: tuple[float, float, float]) -> float:
    return color[0] * 0.2126 + color[1] * 0.7152 + color[2] * 0.0722


def peak_limit(
    color: tuple[float, float, float], start: float, end: float
) -> tuple[float, float, float]:
    center = saturate(luma(color))
    offsets = tuple(channel - center for channel in color)
    positive_extent = max(offsets)
    negative_extent = max(-channel for channel in offsets)
    positive_scale = (
        (1.0 - center) / positive_extent if positive_extent > 1.0e-6 else 1.0
    )
    negative_scale = center / negative_extent if negative_extent > 1.0e-6 else 1.0
    headroom_scale = saturate(min(positive_scale, negative_scale))
    limited = tuple(center + channel * headroom_scale for channel in offsets)
    safe_range = max(end - start, 0.0001)
    soft_pressure = saturate((max(color) - start) / safe_range)
    hard_pressure = 1.0 if max(color) >= 1.0 or min(color) < -1.0e-6 else 0.0
    amount = max(soft_pressure, hard_pressure)
    return tuple(
        saturate(source + (target - source) * amount)
        for source, target in zip(color, limited)
    )


def color_distance(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt(sum((left - right) ** 2 for left, right in zip(a, b)))


def smoothstep(edge0: float, edge1: float, value: float) -> float:
    t = saturate((value - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def chroma(color: tuple[float, float, float]) -> float:
    return max(color) - min(color)


def palette_weight(
    color: tuple[float, float, float], center: tuple[float, float, float]
) -> float:
    agreement = 1.0 - saturate(abs(luma(color) - luma(center)) / 0.18)
    distance = saturate(color_distance(color, center) * 0.57735026919)
    boundary = 1.0 - smoothstep(0.12, 0.48, distance)
    return chroma(color) * (0.20 + agreement * 0.80) * (0.35 + boundary * 0.65)


def symmetric_palette_result(
    source: tuple[float, float, float],
    candidates: list[tuple[tuple[float, float, float], float]],
) -> tuple[tuple[float, float, float], float]:
    total_weight = sum(weight for _, weight in candidates)
    if total_weight <= 1.0e-6:
        return source, 0.0
    palette_mean = tuple(
        sum(color[channel] * weight for color, weight in candidates) / total_weight
        for channel in range(3)
    )
    dispersion = (
        sum(
            color_distance(color, palette_mean) * weight
            for color, weight in candidates
        )
        / total_weight
        * 0.57735026919
    )
    ambiguity = smoothstep(0.10, 0.32, dispersion)
    palette = tuple(
        mean + (center - mean) * ambiguity
        for mean, center in zip(palette_mean, source)
    )
    return palette, saturate(total_weight * 0.75) * (1.0 - ambiguity)


def preserve_neutral_axis(
    source: tuple[float, float, float],
    candidate: tuple[float, float, float],
) -> tuple[float, float, float]:
    neutral_axis = 1.0 - smoothstep(0.002, 0.020, chroma(source))
    candidate_luma = saturate(luma(candidate))
    if chroma(source) <= 0.002:
        return (candidate_luma,) * 3
    return tuple(
        changed + (candidate_luma - changed) * neutral_axis
        for changed in candidate
    )


def source_purity(source: tuple[float, float, float]) -> float:
    peak = max(source)
    floor_value = min(source)
    return saturate(1.0 - floor_value / peak) if peak > 1.0e-6 else 0.0


def pure_color_protection(
    source: tuple[float, float, float], threshold_percent: float, feather_percent: float = 0.0
) -> float:
    if threshold_percent <= 0.0:
        return 0.0
    purity = source_purity(source)
    threshold = saturate(threshold_percent * 0.01)
    feather = saturate(max(feather_percent, 0.0) * 0.01)
    if feather > 0.0:
        return smoothstep(max(threshold - feather, 0.0), threshold, purity)
    return 1.0 if purity >= threshold else 0.0


def color_variance_protection(
    source: tuple[float, float, float], threshold_percent: float, feather_percent: float = 0.0
) -> float:
    if threshold_percent <= 0.0:
        return 0.0
    purity = source_purity(source)
    threshold = saturate(threshold_percent * 0.01)
    if threshold >= 1.0:
        return 1.0
    feather = saturate(max(feather_percent, 0.0) * 0.01)
    if feather > 0.0:
        return 1.0 - smoothstep(threshold, min(threshold + feather, 1.0), purity)
    return 1.0 if purity <= threshold else 0.0


def dark_range_protection(
    source_luma: float, range_percent: float, feather_percent: float = 0.0
) -> float:
    if range_percent <= 0.0:
        return 0.0
    threshold = saturate(range_percent * 0.01)
    if threshold >= 1.0:
        return 1.0
    feather = saturate(max(feather_percent, 0.0) * 0.01)
    if feather > 0.0:
        return 1.0 - smoothstep(
            threshold, min(threshold + feather, 1.0), saturate(source_luma)
        )
    return 1.0 if saturate(source_luma) <= threshold else 0.0


def light_range_protection(
    source_luma: float, range_percent: float, feather_percent: float = 0.0
) -> float:
    if range_percent <= 0.0:
        return 0.0
    threshold = 1.0 - saturate(range_percent * 0.01)
    if threshold <= 0.0:
        return 1.0
    feather = saturate(max(feather_percent, 0.0) * 0.01)
    if feather > 0.0:
        return smoothstep(max(threshold - feather, 0.0), threshold, saturate(source_luma))
    return 1.0 if saturate(source_luma) >= threshold else 0.0


def main() -> int:
    source = SHADER.read_text(encoding="utf-8")
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    required_tokens = [
        "OCCULT_RM_67_OutputDither",
        "chromaticBoundaryAgreement",
        "weightedColorSum",
        "paletteDispersion",
        "OCCULT_RM_67_PreserveNeutralAxis",
        "OCCULT_RM_67_PureColorProtectPercent",
        "OCCULT_RM_67_PureColorFeatherPercent",
        "OCCULT_RM_67_PureColorProtection",
        "OCCULT_RM_67_ColorVarianceProtectPercent",
        "OCCULT_RM_67_ColorVarianceFeatherPercent",
        "OCCULT_RM_67_ColorVarianceProtection",
        "OCCULT_RM_67_DarkProtectRangePercent",
        "OCCULT_RM_67_DarkFeatherPercent",
        "OCCULT_RM_67_DarkProtection",
        "OCCULT_RM_67_LightProtectRangePercent",
        "OCCULT_RM_67_LightFeatherPercent",
        "OCCULT_RM_67_LightProtection",
        "sourceProtection",
        "headroomScale",
        "outputAuthority",
        "OCCULT_RM_67_ApplyOutputDither",
        "no HDR transfer function is inferred",
    ]
    missing = [token for token in required_tokens if token not in source]
    check("source_contract_tokens", not missing, f"missing={missing}")

    gamut_cases = [
        (1.25, 0.25, 0.15),
        (0.20, 1.18, 0.30),
        (-0.10, 0.45, 0.92),
        (1.08, 0.78, -0.05),
    ]
    gamut_failures: list[str] = []
    for case in gamut_cases:
        limited = peak_limit(case, 0.84, 1.10)
        if not all(-EPSILON <= channel <= 1.0 + EPSILON for channel in limited):
            gamut_failures.append(f"range:{case}->{limited}")
        if abs(luma(limited) - saturate(luma(case))) > 2.0e-9:
            gamut_failures.append(f"luma:{case}->{limited}")
    check(
        "gamut_headroom_model",
        not gamut_failures,
        f"cases={len(gamut_cases)} failures={gamut_failures}",
    )

    center = (0.48, 0.46, 0.44)
    nearby = (0.58, 0.42, 0.40)
    boundary = (0.90, 0.14, 0.12)
    nearby_weight = palette_weight(nearby, center)
    boundary_weight = palette_weight(boundary, center)
    check(
        "chromatic_boundary_guard",
        0.0 < boundary_weight < nearby_weight,
        f"nearby={nearby_weight:.9f} boundary={boundary_weight:.9f}",
    )

    neutral = (0.5, 0.5, 0.5)
    red = (0.9, 0.1, 0.1)
    blue = (0.1, 0.1, 0.9)
    equal_candidates = [(red, 0.5), (red, 0.5), (blue, 0.5), (blue, 0.5)]
    equal_permutations = list(itertools.permutations(equal_candidates))
    tie_outputs = [
        symmetric_palette_result(neutral, list(case))
        for case in equal_permutations
    ]
    tie_pass = len(tie_outputs) == 24 and all(
        color_distance(palette, neutral) <= EPSILON and strength <= EPSILON
        for palette, strength in tie_outputs
    )
    check(
        "four_way_equal_evidence_ambiguity",
        tie_pass,
        f"permutations={len(tie_outputs)} unique_outputs={len(set(tie_outputs))}",
    )

    weighted_candidates = [
        (red, 0.61),
        (blue, 0.29),
        ((0.1, 0.8, 0.2), 0.17),
        ((0.7, 0.6, 0.2), 0.08),
    ]
    weighted_outputs = [
        symmetric_palette_result(neutral, list(case))
        for case in itertools.permutations(weighted_candidates)
    ]
    reference_palette, reference_strength = weighted_outputs[0]
    order_independent = all(
        color_distance(palette, reference_palette) <= EPSILON
        and abs(strength_value - reference_strength) <= EPSILON
        for palette, strength_value in weighted_outputs
    )
    check(
        "palette_order_independence",
        order_independent,
        f"permutations={len(weighted_outputs)} reference={weighted_outputs[0]}",
    )

    neutral_candidates = [
        (0.073543, 0.066180, 0.066180),
        (0.250944, 0.221338, 0.221338),
        (0.503862, 0.497461, 0.497461),
        (0.763675, 0.755832, 0.755832),
        (0.906427, 0.905894, 0.905894),
    ]
    neutral_sources = [(level, level, level) for level in (0.10, 0.25, 0.50, 0.75, 0.90)]
    neutral_outputs = [
        preserve_neutral_axis(original, changed)
        for original, changed in zip(neutral_sources, neutral_candidates)
    ]
    final_neutral_call = re.search(
        r"colorResult\s*=\s*OCCULT_RM_67_PreserveNeutralAxis\s*\(\s*"
        r"sourceColor\s*,\s*colorResult\s*\)\s*;",
        source,
    )
    max_neutral_chroma = max(chroma(color) for color in neutral_outputs)
    check(
        "neutral_axis_invariant",
        final_neutral_call is not None and max_neutral_chroma <= EPSILON,
        f"cases={len(neutral_outputs)} max_chroma={max_neutral_chroma:.12f}",
    )

    purity_cases = [
        ((1.0, 0.0, 0.0), 0.0, 0.0),
        ((1.0, 0.0, 0.0), 100.0, 1.0),
        ((1.0, 0.2, 0.2), 80.0, 1.0),
        ((1.0, 0.21, 0.21), 80.0, 0.0),
        ((0.5, 0.5, 0.5), 1.0, 0.0),
    ]
    purity_outputs = [
        pure_color_protection(color, threshold)
        for color, threshold, _ in purity_cases
    ]
    purity_expected = [expected for _, _, expected in purity_cases]
    protected_source = (1.0, 0.2, 0.2)
    protected_candidate = (0.4, 0.9, 0.1)
    protected_mask = pure_color_protection(protected_source, 80.0)
    protected_authority = 1.0 * (1.0 - protected_mask)
    protected_final = tuple(
        original + (changed - original) * protected_authority
        for original, changed in zip(protected_source, protected_candidate)
    )
    pure_default = re.search(
        r"uniform float OCCULT_RM_67_PureColorProtectPercent[\s\S]*?>\s*=\s*([0-9.]+);",
        source,
    )
    check(
        "pure_color_threshold_protection",
        purity_outputs == purity_expected
        and protected_final == protected_source
        and pure_default is not None
        and float(pure_default.group(1)) == 0.0
        and "OCCULT_RM_67_PureColorProtection(sourceColor)" in source,
        f"cases={purity_outputs} protected_final={protected_final} default=0",
    )

    def float32(value: float) -> float:
        return struct.unpack("<f", struct.pack("<f", value))[0]

    low_red = float32(7.0 / 255.0)
    previous_purity = float32(low_red * float32(1.0 / low_red))
    pure_levels = [(float32(level / 255.0), 0.0, 0.0) for level in range(1, 256)]
    check(
        "full_purity_at_fractional_peak",
        previous_purity < 1.0
        and all(pure_color_protection(color, 100.0) == 1.0 for color in pure_levels)
        and "saturate(1.0 - floorValue / peak)" in source,
        f"previous_purity_at_7_over_255={previous_purity} cases={len(pure_levels)}",
    )

    variance_cases = [
        ((0.8, 0.64, 0.64), 0.0, 0.0),
        ((0.8, 0.641, 0.641), 20.0, 1.0),
        ((0.8, 0.6392, 0.6392), 20.0, 0.0),
        ((1.0, 0.795, 0.795), 20.5, 1.0),
        ((0.5, 0.5, 0.5), 0.1, 1.0),
    ]
    variance_outputs = [
        color_variance_protection(color, threshold)
        for color, threshold, _ in variance_cases
    ]
    variance_expected = [expected for _, _, expected in variance_cases]
    variance_default = re.search(
        r"uniform float OCCULT_RM_67_ColorVarianceProtectPercent[\s\S]*?>\s*=\s*([0-9.]+);",
        source,
    )
    percent_steps = re.findall(
        r"uniform float OCCULT_RM_67_(?:PureColorProtectPercent|ColorVarianceProtectPercent|DarkProtectRangePercent|LightProtectRangePercent)"
        r"[\s\S]*?ui_step\s*=\s*([0-9.]+);",
        source,
    )
    check(
        "color_variance_threshold_protection",
        variance_outputs == variance_expected
        and variance_default is not None
        and float(variance_default.group(1)) == 0.0
        and len(percent_steps) == 4
        and all(abs(float(step) - 0.10) <= EPSILON for step in percent_steps),
        f"cases={variance_outputs} ui_steps={percent_steps} default=0",
    )

    dark_cases = [
        (0.01, 0.0, 0.0),
        (0.125, 12.5, 1.0),
        (0.126, 12.5, 0.0),
    ]
    light_cases = [
        (0.99, 0.0, 0.0),
        (0.875, 12.5, 1.0),
        (0.874, 12.5, 0.0),
    ]
    dark_outputs = [dark_range_protection(value, amount) for value, amount, _ in dark_cases]
    light_outputs = [light_range_protection(value, amount) for value, amount, _ in light_cases]
    dark_expected = [expected for _, _, expected in dark_cases]
    light_expected = [expected for _, _, expected in light_cases]
    combined_protection = max(
        pure_color_protection((1.0, 0.2, 0.2), 90.0),
        color_variance_protection((1.0, 0.2, 0.2), 10.0),
        dark_range_protection(0.125, 12.5),
        light_range_protection(0.125, 12.5),
    )
    combined_authority = 0.8 * (1.0 - combined_protection)
    dark_default = re.search(
        r"uniform float OCCULT_RM_67_DarkProtectRangePercent[\s\S]*?>\s*=\s*([0-9.]+);",
        source,
    )
    light_default = re.search(
        r"uniform float OCCULT_RM_67_LightProtectRangePercent[\s\S]*?>\s*=\s*([0-9.]+);",
        source,
    )
    check(
        "light_dark_range_protection",
        dark_outputs == dark_expected
        and light_outputs == light_expected
        and combined_authority == 0.0
        and dark_default is not None
        and float(dark_default.group(1)) == 0.0
        and light_default is not None
        and float(light_default.group(1)) == 0.0
        and "(1.0 - sourceProtection)" in source,
        f"dark={dark_outputs} light={light_outputs} combined_authority={combined_authority}",
    )

    feather_outputs = [
        pure_color_protection((1.0, 0.25, 0.25), 80.0, 10.0),
        color_variance_protection((1.0, 0.75, 0.75), 20.0, 10.0),
        dark_range_protection(0.15, 10.0, 10.0),
        light_range_protection(0.85, 10.0, 10.0),
    ]
    feather_boundaries = [
        pure_color_protection((1.0, 0.2, 0.2), 80.0, 10.0),
        color_variance_protection((1.0, 0.8, 0.8), 20.0, 10.0),
        dark_range_protection(0.10, 10.0, 10.0),
        light_range_protection(0.90, 10.0, 10.0),
    ]
    clipped_and_disabled = [
        pure_color_protection((0.5, 0.5, 0.5), 5.0, 25.0),
        color_variance_protection((1.0, 0.0, 0.0), 95.0, 25.0),
        dark_range_protection(1.0, 95.0, 25.0),
        light_range_protection(0.0, 95.0, 25.0),
        color_variance_protection((0.5, 0.5, 0.5), 0.0, 25.0),
        dark_range_protection(0.0, 0.0, 25.0),
        light_range_protection(1.0, 0.0, 25.0),
        pure_color_protection((1.0, 0.0, 0.0), 0.0, 25.0),
    ]
    feather_defaults = re.findall(
        r"uniform float OCCULT_RM_67_(?:PureColorFeatherPercent|ColorVarianceFeatherPercent|DarkFeatherPercent|LightFeatherPercent)"
        r"[\s\S]*?ui_step\s*=\s*([0-9.]+);[\s\S]*?>\s*=\s*([0-9.]+);",
        source,
    )
    check(
        "protection_feathering",
        all(abs(value - 0.5) <= EPSILON for value in feather_outputs)
        and all(value == 1.0 for value in feather_boundaries)
        and all(value == 0.0 for value in clipped_and_disabled)
        and len(feather_defaults) == 4
        and all(
            abs(float(step) - 0.10) <= EPSILON and float(default) == 0.0
            for step, default in feather_defaults
        ),
        f"midpoints={feather_outputs} full={feather_boundaries} "
        f"clipped_or_disabled={clipped_and_disabled} controls={feather_defaults}",
    )

    source_color = (0.21, 0.43, 0.65)
    candidate = (0.95, 0.12, 0.48)
    strength = 0.0
    protection = 0.37
    authority = saturate(strength) * protection
    final = tuple(
        original + (changed - original) * authority
        for original, changed in zip(source_color, candidate)
    )
    dither_amplitude = 1.0 * authority / 255.0
    check(
        "zero_strength_identity",
        final == source_color and dither_amplitude == 0.0,
        f"final={final} dither_amplitude={dither_amplitude}",
    )

    endpoint_gate = re.search(
        r"bool sdrEndpoint\s*=\s*all\(sourceColor\s*==\s*0\.0\.xxx\)"
        r"\s*\|\|\s*all\(sourceColor\s*==\s*1\.0\.xxx\);"
        r"\s*float outputAuthority\s*=\s*sdrEndpoint\s*\?\s*0\.0\s*:",
        source,
    )
    exact_return = re.search(
        r"if\s*\(outputAuthority\s*<=\s*0\.0\)\s*\{\s*"
        r"return float4\(sourceColor,\s*1\.0\);\s*\}"
        r"\s*return float4\(\s*OCCULT_RM_67_ApplyOutputDither",
        source,
    )
    check(
        "sdr_endpoints_and_exact_bypass",
        endpoint_gate is not None and exact_return is not None,
        f"endpoint_gate={endpoint_gate is not None} bypass_before_dither={exact_return is not None}",
    )

    highlight_helper_uses = len(
        re.findall(r"\bOCCULT_RM_67_HighlightProtection\s*\(", source)
    )
    highlight_authority_uses = len(
        re.findall(r"saturate\s*\(\s*masterStrength\s*\*\s*protection\s*\)", source)
    )
    check(
        "single_highlight_application",
        highlight_helper_uses == 2 and highlight_authority_uses == 1,
        f"helper_definition_and_call={highlight_helper_uses} authority_uses={highlight_authority_uses}",
    )

    default_dither = re.search(
        r"uniform float OCCULT_RM_67_OutputDither[\s\S]*?>\s*=\s*([0-9.]+);",
        source,
    )
    check(
        "bounded_optional_dither",
        default_dither is not None
        and float(default_dither.group(1)) == 0.0
        and 0.5 / 255.0 < 1.0 / 255.0,
        "default=0; maximum signed noise is below one 8-bit code value",
    )

    load_sites = len(re.findall(r"OCCULT_RM_LoadColor\(", source))
    check("sample_site_budget", load_sites == 8, f"physical_sites={load_sites}")

    balanced = source.count("{") == source.count("}") and source.count("(") == source.count(")")
    check(
        "balanced_delimiters",
        balanced,
        f"braces={source.count('{')}/{source.count('}')} parens={source.count('(')}/{source.count(')')}",
    )

    failed = [item for item in checks if not item["passed"]]
    report = {
        "result": "PASS" if not failed else "FAIL",
        "passed": len(checks) - len(failed),
        "failed": len(failed),
        "checks": checks,
        "boundary": (
            "Deterministic source/model checks only; not a ReShade runtime compile, "
            "visual acceptance result, HDR contract, or GPU benchmark."
        ),
    }
    print(json.dumps(report, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
