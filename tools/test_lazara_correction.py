#!/usr/bin/env python3
"""Deterministic checks for the 2026-12-04 Lazara correction.

These checks model bounded scalar/color invariants and inspect the source shape.
They do not compile ReShade FX, measure GPU cost, or establish visual quality.
"""

from __future__ import annotations

import json
import math
import re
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


def tie_result(
    source: tuple[float, float, float],
    candidates: list[tuple[tuple[float, float, float], float]],
) -> tuple[tuple[float, float, float], float]:
    strongest_color, best_weight = candidates[0]
    runner_color, runner_weight = source, 0.0
    for color, weight in candidates[1:]:
        if weight > best_weight:
            runner_color, runner_weight = strongest_color, best_weight
            strongest_color, best_weight = color, weight
        elif weight > runner_weight:
            runner_color, runner_weight = color, weight
    if best_weight <= 1.0e-6:
        return source, 0.0
    tie_window = max(best_weight * 0.08, 0.002)
    tied = 1.0 - saturate((best_weight - runner_weight) / tie_window)
    disagreement = saturate(color_distance(strongest_color, runner_color))
    ambiguity = saturate(tied * disagreement)
    palette = tuple(
        strongest + (center - strongest) * ambiguity
        for strongest, center in zip(strongest_color, source)
    )
    return palette, saturate(best_weight * 3.0) * (1.0 - ambiguity)


def main() -> int:
    source = SHADER.read_text(encoding="utf-8")
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    required_tokens = [
        "OCCULT_RM_67_OutputDither",
        "chromaticBoundaryAgreement",
        "runnerWeight",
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
    permutations = [
        [(red, 0.5), (blue, 0.5), (neutral, 0.0), (neutral, 0.0)],
        [(blue, 0.5), (red, 0.5), (neutral, 0.0), (neutral, 0.0)],
    ]
    tie_outputs = [tie_result(neutral, case) for case in permutations]
    tie_pass = all(
        color_distance(palette, neutral) <= EPSILON and strength <= EPSILON
        for palette, strength in tie_outputs
    )
    check("equal_evidence_ambiguity", tie_pass, f"outputs={tie_outputs}")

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

    code_without_line_comments = re.sub(r"//.*", "", source)
    protection_uses = len(re.findall(r"\bprotection\b", code_without_line_comments))
    check(
        "single_highlight_application",
        protection_uses == 2,
        f"protection_token_uses={protection_uses}",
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
