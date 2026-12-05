#include "ReShade.fxh"
#include "../header/OCCULT_Box_All.fxh"
#include "../header/MIXSR_API_DebugVisibility.fxh"

// Source-derived color recovery with an exact neutral-axis invariant,
// order-independent local palette harmony, and muddy-region-only chromatic
// separation. The compatibility path operates on normalized SDR backbuffer
// RGB; no HDR transfer function is inferred.

uniform int OCCULT_RM_67_Enable
< ui_type = "combo"; ui_category = "Occult Box / RM / lazara"; ui_label = "Enable lazara"; ui_items = "Off\0On\0"; ui_tooltip = "Master enable for the compact muddy-scene color revival filter."; > = 1;

uniform int OCCULT_RM_67_InvertColorRecovery
< ui_type = "combo"; ui_category = "Occult Box / RM / lazara"; ui_label = "Invert Color Recovery"; ui_items = "Recover Color\0Degrade Color\0"; ui_tooltip = "Recover Color: applies source-derived color correction.\nDegrade Color: disables recovery, removes admitted chroma, and preserves source luma.\nThis changes the final effect output; it is not a diagnostic display mode."; > = 0;

uniform float OCCULT_RM_67_ColorStrength
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Color Strength"; ui_min = 0.00; ui_max = 2.60; ui_step = 0.01; ui_tooltip = "Master strength for recovery or deliberate degradation. Zero returns the source image exactly. Recovery increases only observed hue evidence and does not assign a fixed color."; > = 1.45;

uniform float OCCULT_RM_67_MutedColorLift
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Muted Color Lift"; ui_min = 0.00; ui_max = 2.60; ui_step = 0.01; ui_tooltip = "Extra chroma recovery for colors that are present but look washed out or muddy."; > = 1.75;

uniform float OCCULT_RM_67_Vibrancy
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Dominant Hue Vibrancy"; ui_min = 0.00; ui_max = 3.00; ui_step = 0.01; ui_tooltip = "Moves an observed source or locally dominant hue toward a more vivid luma-preserving version. Green receives this lift only when green evidence dominates."; > = 1.65;

uniform float OCCULT_RM_67_PaletteMigration
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Muted Hue Migration"; ui_min = 0.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Allows a weak but non-neutral source hue to move slightly toward the strongest nearby observed hue. Fully neutral surfaces remain protected."; > = 0.20;

uniform float OCCULT_RM_67_ToneContrast
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Tone Contrast"; ui_min = 0.50; ui_max = 2.10; ui_step = 0.01; ui_tooltip = "Small tone-shape push before color revival so muddy scenes do not stay flat."; > = 1.14;

uniform float OCCULT_RM_67_Warmth
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Manual Temperature Bias"; ui_min = -1.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Optional artistic override: negative cools and positive warms. Zero is neutral and leaves automatic promotion entirely source- and harmony-derived."; > = 0.00;

uniform float OCCULT_RM_67_LiveSchemeBoost
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Harmony Boost"; ui_min = 0.00; ui_max = 3.20; ui_step = 0.01; ui_tooltip = "Strengthens existing colors when their hue has an analogous, complementary, triadic, or split-complement relationship with the nearby chromatic palette. No hue family is preferred."; > = 1.55;

uniform float OCCULT_RM_67_SchemePull
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Harmony Guidance"; ui_min = 0.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Controls how strongly local color relationships guide recovery strength. It does not rotate or replace the source hue."; > = 0.24;

uniform float OCCULT_RM_67_HueWidth
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Harmony Tolerance"; ui_min = 0.02; ui_max = 0.25; ui_step = 0.005; ui_tooltip = "Tolerance around analogous, complementary, triadic, and split-complement relationships in the local palette."; > = 0.09;

uniform float OCCULT_RM_67_HighlightProtect
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Highlight Protect"; ui_min = 0.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Reduces the effect in bright highlights so revived color does not turn into glow wash."; > = 0.60;

uniform float OCCULT_RM_67_OutputDither
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Output Dither"; ui_min = 0.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Adds bounded one-code-value spatial dither to the final SDR result. Zero preserves the historical undithered output."; > = 0.00;

uniform float OCCULT_RM_67_PureColorProtectPercent
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Pure Color Protect Threshold (%)"; ui_min = 0.00; ui_max = 100.00; ui_step = 0.10; ui_tooltip = "Protects source RGB colors whose HSV-style saturation is at or above this percentage. Protected pixels return the source exactly, including zero output dither. Zero disables this protection."; > = 0.00;

uniform float OCCULT_RM_67_PureColorFeatherPercent
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Pure Color Feather (%)"; ui_min = 0.00; ui_max = 25.00; ui_step = 0.10; ui_tooltip = "Fades pure-color protection in below its threshold across this saturation width. Zero keeps a hard threshold."; > = 0.00;

uniform float OCCULT_RM_67_ColorVarianceProtectPercent
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Color Variance Protect Threshold (%)"; ui_min = 0.00; ui_max = 100.00; ui_step = 0.10; ui_tooltip = "Opposite side of Pure Color Protect: protects low-purity source RGB colors whose HSV-style saturation is at or below this percentage. Zero disables this protection."; > = 0.00;

uniform float OCCULT_RM_67_ColorVarianceFeatherPercent
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Color Variance Feather (%)"; ui_min = 0.00; ui_max = 25.00; ui_step = 0.10; ui_tooltip = "Fades low-purity protection out above its threshold across this saturation width. Zero keeps a hard threshold."; > = 0.00;

uniform float OCCULT_RM_67_DarkProtectRangePercent
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Dark Range Protect (%)"; ui_min = 0.00; ui_max = 100.00; ui_step = 0.10; ui_tooltip = "Protects the darkest selected percentage of normalized SDR source luma. Ten protects luma from zero through ten percent. Zero disables this protection."; > = 0.00;

uniform float OCCULT_RM_67_DarkFeatherPercent
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Dark Range Feather (%)"; ui_min = 0.00; ui_max = 25.00; ui_step = 0.10; ui_tooltip = "Fades dark protection out above its protected range across this luma width. Zero keeps a hard threshold."; > = 0.00;

uniform float OCCULT_RM_67_LightProtectRangePercent
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Light Range Protect (%)"; ui_min = 0.00; ui_max = 100.00; ui_step = 0.10; ui_tooltip = "Protects the brightest selected percentage of normalized SDR source luma. Ten protects luma from ninety through one hundred percent. Zero disables this protection."; > = 0.00;

uniform float OCCULT_RM_67_LightFeatherPercent
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Light Range Feather (%)"; ui_min = 0.00; ui_max = 25.00; ui_step = 0.10; ui_tooltip = "Fades light protection in below its protected range across this luma width. Zero keeps a hard threshold."; > = 0.00;

uniform float OCCULT_RM_67_MudSaturationCeiling
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Mud Saturation Ceiling"; ui_min = 0.02; ui_max = 0.50; ui_step = 0.005; ui_tooltip = "Upper saturation limit for classifying a region as muddy. Lower values target only flatter neutrals; higher values reach further into dirty browns."; > = 0.18;

uniform float OCCULT_RM_67_MudContrastCeiling
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Mud Contrast Ceiling"; ui_min = 0.01; ui_max = 0.30; ui_step = 0.005; ui_tooltip = "Upper local-contrast limit for muddy-region detection. Lower values keep the chromatic split off high-detail edges."; > = 0.09;

uniform float OCCULT_RM_67_MudMidpoint
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Mud Midpoint"; ui_min = 0.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Brightness center where muddy-region treatment is favored most."; > = 0.46;

uniform float OCCULT_RM_67_MudMidWidth
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Mud Mid Width"; ui_min = 0.05; ui_max = 0.60; ui_step = 0.01; ui_tooltip = "Brightness width around the muddy midpoint that still qualifies for the muddy-region treatment."; > = 0.28;

uniform float OCCULT_RM_67_ChromaticSplitPixels
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Chromatic Split Pixels"; ui_min = 0.00; ui_max = 4.00; ui_step = 0.01; ui_tooltip = "How far the muddy-only chromatic split may separate the red and blue samples."; > = 0.85;

uniform float OCCULT_RM_67_ChromaticSplitBlend
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Chromatic Split Blend"; ui_min = 0.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Blend amount of the muddy-only chromatic aberration accent."; > = 0.40;

uniform int OCCULT_RM_67_View
< ui_type = "combo"; ui_category = "Occult Box / RM / lazara"; ui_label = "View"; ui_items = "Final Composite\0Color Result\0Mud Mask\0Invigorate Mask\0Local Contrast\0Chromatic Split Only\0Local Palette\0Harmony Support\0Vibrancy Drive\0Hue Migration\0Pure Color Protection\0Color Variance Protection\0Dark Protection\0Light Protection\0Combined Source Protection\0"; ui_tooltip = "Shows the selected recovery or degradation result, masks, source-derived palette, harmony support, color protections, tonal protections, or their combined source-return mask."; > = 0;

uniform int OCCULT_RM_67_DebugPostMode
< ui_type = "combo"; ui_category = "Occult Box / RM / lazara"; ui_label = "Debug Visibility Mode"; ui_items = "Normal Adjusted\0Lift Floor\0Heat Luma\0Threshold Mask\0Invert\0"; ui_tooltip = "Post-processes non-final diagnostics for readability only."; > = 0;

uniform float OCCULT_RM_67_DebugExposure
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Debug Exposure"; ui_min = 0.00; ui_max = 8.00; ui_step = 0.01; ui_tooltip = "Brightens weak diagnostics before gamma."; > = 1.00;

uniform float OCCULT_RM_67_DebugBias
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Debug Bias"; ui_min = -1.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Adds brightness before contrast and gamma for diagnostics."; > = 0.00;

uniform float OCCULT_RM_67_DebugContrast
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Debug Contrast"; ui_min = 0.00; ui_max = 8.00; ui_step = 0.01; ui_tooltip = "Stretches diagnostics around mid-gray."; > = 1.00;

uniform float OCCULT_RM_67_DebugGamma
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Debug Gamma"; ui_min = 0.10; ui_max = 4.00; ui_step = 0.01; ui_tooltip = "Curves diagnostics after exposure and contrast."; > = 1.00;

uniform float OCCULT_RM_67_DebugFloor
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Debug Floor"; ui_min = 0.00; ui_max = 0.50; ui_step = 0.005; ui_tooltip = "Minimum visible floor for diagnostics."; > = 0.00;

uniform float OCCULT_RM_67_DebugThreshold
< ui_type = "slider"; ui_category = "Occult Box / RM / lazara"; ui_label = "Debug Threshold"; ui_min = 0.00; ui_max = 1.00; ui_step = 0.01; ui_tooltip = "Threshold used only by Threshold Mask mode."; > = 0.50;

float OCCULT_RM_67_BellMask(float value, float pivot, float width)
{
    float safeWidth = max(width, 0.0001);
    return saturate(1.0 - abs(value - pivot) * rcp(safeWidth));
}

float3 OCCULT_RM_67_PeakLimit(float3 color, float start, float end)
{
    float centerLuma = saturate(OCCULT_RM_Luma(color));
    float3 chromaOffset = color - centerLuma.xxx;
    float positiveExtent = max(
        chromaOffset.r,
        max(chromaOffset.g, chromaOffset.b));
    float negativeExtent = max(
        -chromaOffset.r,
        max(-chromaOffset.g, -chromaOffset.b));
    float positiveScale = (positiveExtent > 0.000001)
        ? (1.0 - centerLuma) * rcp(positiveExtent)
        : 1.0;
    float negativeScale = (negativeExtent > 0.000001)
        ? centerLuma * rcp(negativeExtent)
        : 1.0;
    float headroomScale = saturate(min(positiveScale, negativeScale));
    float3 headroomLimited = centerLuma.xxx + chromaOffset * headroomScale;

    float peak = max(color.r, max(color.g, color.b));
    float floorValue = min(color.r, min(color.g, color.b));
    float safeRange = max(end - start, 0.0001);
    float softPressure = saturate((peak - start) * rcp(safeRange));
    float hardPressure = max(
        step(1.0, peak),
        step(0.000001, -floorValue));
    float limitAmount = max(softPressure, hardPressure);
    return saturate(lerp(color, headroomLimited, limitAmount));
}

float OCCULT_RM_67_PaletteWeight(
    float3 color,
    float3 centerColor,
    float centerLuma)
{
    float chroma = OCCULT_RM_Chroma(color);
    float lumaAgreement = 1.0 - saturate(
        abs(OCCULT_RM_Luma(color) - centerLuma) * rcp(0.18));
    float colorDistance = saturate(
        length(color - centerColor) * 0.57735026919);
    float chromaticBoundaryAgreement =
        1.0 - smoothstep(0.12, 0.48, colorDistance);
    return chroma *
        (0.20 + lumaAgreement * 0.80) *
        (0.35 + chromaticBoundaryAgreement * 0.65);
}

void OCCULT_RM_67_LocalContext(
    float2 uv,
    float2 pixelSize,
    float3 sourceColor,
    out float localContrast,
    out float3 paletteColor,
    out float paletteStrength)
{
    float3 leftColor = OCCULT_RM_LoadColor(
        uv + float2(-pixelSize.x, 0.0)).rgb;
    float3 rightColor = OCCULT_RM_LoadColor(
        uv + float2(pixelSize.x, 0.0)).rgb;
    float3 upColor = OCCULT_RM_LoadColor(
        uv + float2(0.0, -pixelSize.y)).rgb;
    float3 downColor = OCCULT_RM_LoadColor(
        uv + float2(0.0, pixelSize.y)).rgb;

    float centerLuma = OCCULT_RM_Luma(sourceColor);
    float leftLuma = OCCULT_RM_Luma(leftColor);
    float rightLuma = OCCULT_RM_Luma(rightColor);
    float upLuma = OCCULT_RM_Luma(upColor);
    float downLuma = OCCULT_RM_Luma(downColor);

    float horizontal = max(
        abs(centerLuma - leftLuma),
        abs(centerLuma - rightLuma));
    float vertical = max(
        abs(centerLuma - upLuma),
        abs(centerLuma - downLuma));
    localContrast = max(horizontal, vertical);

    float leftWeight = OCCULT_RM_67_PaletteWeight(
        leftColor, sourceColor, centerLuma);
    float rightWeight = OCCULT_RM_67_PaletteWeight(
        rightColor, sourceColor, centerLuma);
    float upWeight = OCCULT_RM_67_PaletteWeight(
        upColor, sourceColor, centerLuma);
    float downWeight = OCCULT_RM_67_PaletteWeight(
        downColor, sourceColor, centerLuma);

    float totalWeight =
        leftWeight + rightWeight + upWeight + downWeight;
    paletteColor = sourceColor;
    paletteStrength = 0.0;
    if (totalWeight > 0.000001)
    {
        float safeWeight = rcp(totalWeight);
        float3 weightedColorSum =
            leftColor * leftWeight +
            rightColor * rightWeight +
            upColor * upWeight +
            downColor * downWeight;
        float3 paletteMean = weightedColorSum * safeWeight;
        float paletteDispersion =
            (length(leftColor - paletteMean) * leftWeight +
             length(rightColor - paletteMean) * rightWeight +
             length(upColor - paletteMean) * upWeight +
             length(downColor - paletteMean) * downWeight) *
            safeWeight * 0.57735026919;
        float ambiguity = smoothstep(0.10, 0.32, paletteDispersion);
        float evidence = saturate(totalWeight * 0.75);
        paletteColor = lerp(paletteMean, sourceColor, ambiguity);
        paletteStrength = evidence * (1.0 - ambiguity);
    }
    paletteColor = saturate(paletteColor);
}

float3 OCCULT_RM_67_PreserveNeutralAxis(
    float3 sourceColor,
    float3 candidateColor)
{
    float sourceChroma = OCCULT_RM_Chroma(sourceColor);
    float candidateLuma = saturate(OCCULT_RM_Luma(candidateColor));
    if (sourceChroma <= 0.002)
    {
        return candidateLuma.xxx;
    }
    float neutralAxis =
        1.0 - smoothstep(0.002, 0.020, sourceChroma);
    return lerp(candidateColor, candidateLuma.xxx, neutralAxis);
}

float OCCULT_RM_67_HighlightProtection(float luma)
{
    float highlightMask = smoothstep(0.68, 0.98, luma);
    return lerp(1.0, 1.0 - highlightMask, saturate(OCCULT_RM_67_HighlightProtect));
}

float3 OCCULT_RM_67_RGBtoHSV(float3 c)
{
    float4 K = float4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
    float4 p = (c.g < c.b) ? float4(c.bg, K.wz) : float4(c.gb, K.xy);
    float4 q = (c.r < p.x) ? float4(p.xyw, c.r) : float4(c.r, p.yzx);
    float d = q.x - min(q.w, q.y);
    float e = 0.000010;
    return float3(abs(q.z + (q.w - q.y) / (6.0 * d + e)), d / (q.x + e), q.x);
}

float3 OCCULT_RM_67_HSVtoRGB(float3 hsv)
{
    float3 p = abs(frac(hsv.xxx + float3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
    return hsv.z * lerp(1.0.xxx, saturate(p - 1.0), hsv.y);
}

float OCCULT_RM_67_SourcePurity(float3 sourceColor)
{
    float peak = max(
        sourceColor.r,
        max(sourceColor.g, sourceColor.b));
    float floorValue = min(
        sourceColor.r,
        min(sourceColor.g, sourceColor.b));
    return (peak > 0.000001)
        ? saturate(1.0 - floorValue / peak)
        : 0.0;
}

float OCCULT_RM_67_PureColorProtection(float3 sourceColor)
{
    float thresholdPercent = max(
        OCCULT_RM_67_PureColorProtectPercent,
        0.0);
    if (thresholdPercent <= 0.0)
    {
        return 0.0;
    }

    float purity = OCCULT_RM_67_SourcePurity(sourceColor);
    float threshold = saturate(thresholdPercent * 0.01);
    float feather = saturate(
        max(OCCULT_RM_67_PureColorFeatherPercent, 0.0) * 0.01);
    if (feather > 0.0)
    {
        return smoothstep(
            max(threshold - feather, 0.0),
            threshold,
            purity);
    }
    return step(threshold, purity);
}

float OCCULT_RM_67_ColorVarianceProtection(float3 sourceColor)
{
    float thresholdPercent = max(
        OCCULT_RM_67_ColorVarianceProtectPercent,
        0.0);
    if (thresholdPercent <= 0.0)
    {
        return 0.0;
    }

    float purity = OCCULT_RM_67_SourcePurity(sourceColor);
    float threshold = saturate(thresholdPercent * 0.01);
    if (threshold >= 1.0)
    {
        return 1.0;
    }
    float feather = saturate(
        max(OCCULT_RM_67_ColorVarianceFeatherPercent, 0.0) * 0.01);
    if (feather > 0.0)
    {
        return 1.0 - smoothstep(
            threshold,
            min(threshold + feather, 1.0),
            purity);
    }
    return step(purity, threshold);
}

float OCCULT_RM_67_DarkProtection(float sourceLuma)
{
    float rangePercent = max(
        OCCULT_RM_67_DarkProtectRangePercent,
        0.0);
    if (rangePercent <= 0.0)
    {
        return 0.0;
    }

    float threshold = saturate(rangePercent * 0.01);
    if (threshold >= 1.0)
    {
        return 1.0;
    }
    float feather = saturate(
        max(OCCULT_RM_67_DarkFeatherPercent, 0.0) * 0.01);
    if (feather > 0.0)
    {
        return 1.0 - smoothstep(
            threshold,
            min(threshold + feather, 1.0),
            saturate(sourceLuma));
    }
    return step(saturate(sourceLuma), threshold);
}

float OCCULT_RM_67_LightProtection(float sourceLuma)
{
    float rangePercent = max(
        OCCULT_RM_67_LightProtectRangePercent,
        0.0);
    if (rangePercent <= 0.0)
    {
        return 0.0;
    }

    float threshold = 1.0 - saturate(rangePercent * 0.01);
    if (threshold <= 0.0)
    {
        return 1.0;
    }
    float feather = saturate(
        max(OCCULT_RM_67_LightFeatherPercent, 0.0) * 0.01);
    if (feather > 0.0)
    {
        return smoothstep(
            max(threshold - feather, 0.0),
            threshold,
            saturate(sourceLuma));
    }
    return step(threshold, saturate(sourceLuma));
}

float OCCULT_RM_67_HueDistance(float a, float b)
{
    float d = abs(frac(a - b + 0.5) - 0.5);
    return min(d, 1.0 - d);
}

float OCCULT_RM_67_HueLerp(float sourceHue, float targetHue, float amount)
{
    float delta = frac(targetHue - sourceHue + 0.5) - 0.5;
    return frac(sourceHue + delta * saturate(amount) + 1.0);
}

float OCCULT_RM_67_HueEvidence(float3 color)
{
    float3 hsv = OCCULT_RM_67_RGBtoHSV(color);
    float chroma = OCCULT_RM_Chroma(color);
    return saturate(hsv.y * 1.20 + chroma * 0.80);
}

float OCCULT_RM_67_PaletteDominance(
    float3 sourceColor,
    float3 paletteColor,
    float paletteStrength)
{
    float sourceEvidence = OCCULT_RM_67_HueEvidence(sourceColor);
    float paletteEvidence =
        OCCULT_RM_67_HueEvidence(paletteColor) *
        saturate(paletteStrength);
    return saturate(
        (paletteEvidence - sourceEvidence + 0.08) * 4.0);
}

float OCCULT_RM_67_HueMigrationAmount(
    float3 sourceColor,
    float3 paletteColor,
    float paletteStrength)
{
    float3 sourceHSV = OCCULT_RM_67_RGBtoHSV(sourceColor);
    float weakColorSeed =
        smoothstep(0.015, 0.12, sourceHSV.y) *
        (1.0 - smoothstep(0.48, 0.78, sourceHSV.y));
    float paletteDominance = OCCULT_RM_67_PaletteDominance(
        sourceColor,
        paletteColor,
        paletteStrength);
    return saturate(
        max(OCCULT_RM_67_PaletteMigration, 0.0) *
        weakColorSeed *
        paletteDominance);
}

float OCCULT_RM_67_VibrancyDrive(
    float3 sourceColor,
    float3 paletteColor,
    float paletteStrength,
    float harmonySupport)
{
    float sourceEvidence = OCCULT_RM_67_HueEvidence(sourceColor);
    float paletteEvidence =
        OCCULT_RM_67_HueEvidence(paletteColor) *
        saturate(paletteStrength);
    float dominantEvidence = max(sourceEvidence, paletteEvidence);
    return saturate(
        max(OCCULT_RM_67_Vibrancy, 0.0) *
        0.42 *
        (0.30 + dominantEvidence * 0.50 + saturate(harmonySupport) * 0.35));
}

float OCCULT_RM_67_HarmonyBand(
    float hueDistance,
    float relationshipCenter,
    float width,
    float feather)
{
    return 1.0 - smoothstep(
        width,
        width + feather,
        abs(hueDistance - relationshipCenter));
}

float OCCULT_RM_67_ColorTheorySupport(
    float3 sourceColor,
    float3 paletteColor,
    float paletteStrength)
{
    float3 sourceHSV = OCCULT_RM_67_RGBtoHSV(sourceColor);
    float3 paletteHSV = OCCULT_RM_67_RGBtoHSV(paletteColor);
    float distance = OCCULT_RM_67_HueDistance(
        sourceHSV.x,
        paletteHSV.x);
    float width = max(OCCULT_RM_67_HueWidth * 0.45, 0.01);
    float feather = max(width * 0.75, 0.01);

    float analogous = OCCULT_RM_67_HarmonyBand(
        distance, 0.0, width, feather);
    float triadic = OCCULT_RM_67_HarmonyBand(
        distance, 1.0 / 3.0, width, feather);
    float splitComplement = OCCULT_RM_67_HarmonyBand(
        distance, 5.0 / 12.0, width, feather);
    float complementary = OCCULT_RM_67_HarmonyBand(
        distance, 0.5, width, feather);

    float relationship = max(
        analogous,
        max(
            complementary * 0.95,
            max(triadic * 0.85, splitComplement * 0.75)));
    float sourceHueTrust = saturate(sourceHSV.y * 1.50);
    float paletteHueTrust = saturate(
        paletteHSV.y * max(paletteStrength, 0.0) * 1.50);
    return saturate(
        relationship * sourceHueTrust * paletteHueTrust);
}

float3 OCCULT_RM_67_TonePreserve(float3 color)
{
    float luma = OCCULT_RM_Luma(color);
    float shapedLuma = saturate((luma - 0.5) * max(OCCULT_RM_67_ToneContrast, 0.0) + 0.5);
    return OCCULT_RM_67_PeakLimit(shapedLuma.xxx + (color - luma.xxx), 0.84, 1.12);
}

float3 OCCULT_RM_67_WarmCool(float3 color)
{
    float amount = OCCULT_RM_67_Warmth;
    float3 tinted = color;

    if (amount >= 0.0)
    {
        tinted *= float3(1.0 + amount * 0.10, 1.0 + amount * 0.03, 1.0 - amount * 0.10);
    }
    else
    {
        float cool = -amount;
        tinted *= float3(1.0 - cool * 0.10, 1.0 + cool * 0.02, 1.0 + cool * 0.12);
    }

    float sourceLuma = OCCULT_RM_Luma(color);
    float tintedLuma = max(OCCULT_RM_Luma(tinted), 0.000001);
    float preserve = lerp(1.0, sourceLuma * rcp(tintedLuma), 0.65);
    return OCCULT_RM_67_PeakLimit(tinted * preserve, 0.86, 1.10);
}

float3 OCCULT_RM_67_Revive(
    float3 sourceColor,
    float recoveryHue,
    float sourceHarmonySupport,
    float sourceVibrancyDrive,
    float invigorateMask)
{
    float3 toned = OCCULT_RM_67_TonePreserve(sourceColor);
    float safeInvigorate = saturate(invigorateMask);
    float3 sourceHSV = OCCULT_RM_67_RGBtoHSV(sourceColor);
    float3 tonedHSV = OCCULT_RM_67_RGBtoHSV(toned);
    float sourceChroma = OCCULT_RM_Chroma(sourceColor);
    float mutedMask = 1.0 - tonedHSV.y;
    float vibranceMask = 1.0 - saturate(tonedHSV.y * rcp(max(tonedHSV.z, 0.000001)));
    float neutralSurface = (1.0 - saturate(sourceChroma * rcp(0.12))) * smoothstep(0.28, 0.92, sourceHSV.z);
    float neutralGuard = saturate(neutralSurface);
    float harmonySupport = saturate(sourceHarmonySupport) *
        (1.0 - neutralGuard);
    float harmonyGuidance = saturate(OCCULT_RM_67_SchemePull);
    float guidedPromotion = lerp(
        1.0,
        lerp(0.55, 1.25, harmonySupport),
        harmonyGuidance);
    float harmonyBoost =
        max(OCCULT_RM_67_LiveSchemeBoost, 0.0) *
        harmonySupport *
        safeInvigorate;
    float sameHueSatGain =
        safeInvigorate *
        (0.06 + max(OCCULT_RM_67_ColorStrength, 0.0) * 0.12 + max(OCCULT_RM_67_MutedColorLift, 0.0) * 0.16) *
        (0.25 + mutedMask * 0.75) *
        (0.55 + vibranceMask * 0.45) *
        (1.0 + harmonyBoost * 0.18) *
        guidedPromotion *
        lerp(1.0, 0.06, neutralGuard);

    float sameHueValueGain =
        safeInvigorate *
        (0.01 +
         max(OCCULT_RM_67_MutedColorLift, 0.0) * 0.02 +
         harmonyBoost * 0.012) *
        (0.30 + mutedMask * 0.70) *
        guidedPromotion *
        lerp(1.0, 0.45, neutralGuard);

    float3 revivedHSV = tonedHSV;
    revivedHSV.x = recoveryHue;
    float recoveredSaturation = saturate(
        tonedHSV.y + sameHueSatGain);
    float dominantEvidence = max(
        OCCULT_RM_67_HueEvidence(sourceColor),
        saturate(sourceHarmonySupport));
    float vibrantTarget = saturate(max(
        recoveredSaturation,
        0.46 +
        dominantEvidence * 0.34 +
        harmonySupport * 0.12));
    revivedHSV.y = lerp(
        recoveredSaturation,
        vibrantTarget,
        saturate(sourceVibrancyDrive) * (1.0 - neutralGuard));
    revivedHSV.z = saturate(tonedHSV.z * (1.0 + sameHueValueGain));

    float3 vividRGB = OCCULT_RM_67_HSVtoRGB(revivedHSV);
    float tonedLuma = OCCULT_RM_Luma(toned);
    float vividLuma = OCCULT_RM_Luma(vividRGB);
    float3 lumaRestored = max(
        vividRGB + (tonedLuma - vividLuma).xxx,
        0.0.xxx);
    float3 revived = OCCULT_RM_67_PeakLimit(
        lerp(vividRGB, lumaRestored, 0.75),
        0.82,
        1.18);
    revived = lerp(revived, OCCULT_RM_67_WarmCool(revived), safeInvigorate);
    float3 neutralBase = lerp(toned, sourceColor, 0.70);
    revived = lerp(revived, neutralBase, neutralGuard * 0.88);
    return lerp(sourceColor, revived, safeInvigorate);
}

float3 OCCULT_RM_67_DegradeColor(
    float3 sourceColor,
    float harmonySupport,
    float vibrancyDrive,
    float admissionMask)
{
    float sourceLuma = OCCULT_RM_Luma(sourceColor);
    float admittedEvidence = saturate(max(
        max(harmonySupport, vibrancyDrive),
        admissionMask));
    float degradation = saturate(
        0.58 + admittedEvidence * 0.34);
    return saturate(lerp(sourceColor, sourceLuma.xxx, degradation));
}

float OCCULT_RM_67_InterleavedGradientNoise(float2 pixelPosition)
{
    return frac(
        52.9829189 *
        frac(dot(pixelPosition, float2(0.06711056, 0.00583715))));
}

float3 OCCULT_RM_67_ApplyOutputDither(
    float3 color,
    float2 pixelPosition,
    float outputAuthority)
{
    float noise =
        OCCULT_RM_67_InterleavedGradientNoise(pixelPosition) - 0.5;
    float amplitude =
        saturate(OCCULT_RM_67_OutputDither) *
        saturate(outputAuthority) *
        rcp(255.0);
    return saturate(color + noise.xxx * amplitude);
}

float4 OCCULT_RM_67_PS(float4 pos : SV_Position, float2 uv : TEXCOORD) : SV_Target
{
    float2 uvSafe = OCCULT_RM_ClampUV(uv);
    float2 pixelSize = OCCULT_RM_PixelSize();
    float3 sourceColor = OCCULT_RM_LoadColor(uvSafe).rgb;

    if (OCCULT_RM_67_Enable == 0)
    {
        return float4(sourceColor, 1.0);
    }

    float luma = OCCULT_RM_Luma(sourceColor);
    float chroma = OCCULT_RM_Chroma(sourceColor);
    float localContrast = 0.0;
    float3 localPalette = sourceColor;
    float paletteStrength = 0.0;
    OCCULT_RM_67_LocalContext(
        uvSafe,
        pixelSize,
        sourceColor,
        localContrast,
        localPalette,
        paletteStrength);
    float protection = OCCULT_RM_67_HighlightProtection(luma);
    float midMask = OCCULT_RM_67_BellMask(luma, OCCULT_RM_67_MudMidpoint, OCCULT_RM_67_MudMidWidth);

    float muddySaturation = 1.0 - saturate(chroma * rcp(max(OCCULT_RM_67_MudSaturationCeiling, 0.0001)));
    float muddyFlatness = 1.0 - saturate(localContrast * rcp(max(OCCULT_RM_67_MudContrastCeiling, 0.0001)));
    float mudMask = saturate(muddySaturation * muddyFlatness * midMask);

    float lowSatRecovery = 1.0 - saturate(chroma * rcp(max(OCCULT_RM_67_MudSaturationCeiling * 1.35, 0.0001)));
    float existingColor = OCCULT_RM_ChromaKeep(chroma, 0.015);
    float popContrast = saturate(localContrast * rcp(max(OCCULT_RM_67_MudContrastCeiling * 1.45, 0.0001)));
    float invigorateMask = saturate(max(existingColor * 0.35, lowSatRecovery) * (0.65 + midMask * 0.45) * (0.85 + popContrast * 0.40));
    float localColorAuthority = saturate(max(
        existingColor,
        OCCULT_RM_67_HueEvidence(localPalette) *
        paletteStrength));
    float mudHoldStrength = lerp(
        0.92,
        0.30,
        saturate(localColorAuthority * 1.50));
    float mudColorHold = saturate(mudMask * mudHoldStrength);
    float reviveMask = saturate(invigorateMask * (1.0 - mudColorHold));

    float harmonySupport = OCCULT_RM_67_ColorTheorySupport(
        sourceColor,
        localPalette,
        paletteStrength);
    float hueMigration = OCCULT_RM_67_HueMigrationAmount(
        sourceColor,
        localPalette,
        paletteStrength);
    float3 sourceHSV = OCCULT_RM_67_RGBtoHSV(sourceColor);
    float3 paletteHSV = OCCULT_RM_67_RGBtoHSV(localPalette);
    float recoveryHue = OCCULT_RM_67_HueLerp(
        sourceHSV.x,
        paletteHSV.x,
        hueMigration);
    float vibrancyDrive = OCCULT_RM_67_VibrancyDrive(
        sourceColor,
        localPalette,
        paletteStrength,
        harmonySupport);

    float3 revived = sourceColor;
    float3 colorResult = sourceColor;
    float3 splitColor = sourceColor;
    if (OCCULT_RM_67_InvertColorRecovery != 0)
    {
        colorResult = OCCULT_RM_67_DegradeColor(
            sourceColor,
            harmonySupport,
            vibrancyDrive,
            reviveMask);
    }
    else
    {
        revived = OCCULT_RM_67_Revive(
            sourceColor,
            recoveryHue,
            harmonySupport,
            vibrancyDrive,
            reviveMask);

        float2 splitDir = uvSafe - float2(0.5, 0.5);
        float splitLen = max(length(splitDir), 0.0001);
        splitDir *= rcp(splitLen);
        float2 splitOffset = splitDir * pixelSize * max(OCCULT_RM_67_ChromaticSplitPixels, 0.0) * mudMask;

        float3 splitSource = float3(
            OCCULT_RM_LoadColor(uvSafe + splitOffset).r,
            OCCULT_RM_LoadColor(uvSafe).g,
            OCCULT_RM_LoadColor(uvSafe - splitOffset).b);
        float3 splitRevived = OCCULT_RM_67_Revive(
            splitSource,
            recoveryHue,
            harmonySupport,
            vibrancyDrive * 0.35,
            reviveMask);
        splitColor = lerp(splitRevived, splitSource, mudColorHold);

        float splitBlend = saturate(mudMask * OCCULT_RM_67_ChromaticSplitBlend);
        colorResult = OCCULT_RM_67_PeakLimit(lerp(revived, splitColor, splitBlend), 0.84, 1.10);
    }
    colorResult = OCCULT_RM_67_PreserveNeutralAxis(
        sourceColor,
        colorResult);
    float masterStrength = saturate(max(OCCULT_RM_67_ColorStrength, 0.0));
    float pureColorProtection =
        OCCULT_RM_67_PureColorProtection(sourceColor);
    float colorVarianceProtection =
        OCCULT_RM_67_ColorVarianceProtection(sourceColor);
    float darkProtection = OCCULT_RM_67_DarkProtection(luma);
    float lightProtection = OCCULT_RM_67_LightProtection(luma);
    float sourceProtection = max(
        max(pureColorProtection, colorVarianceProtection),
        max(darkProtection, lightProtection));
    // Preserve the sampled black and white endpoints, including with dither enabled.
    bool sdrEndpoint =
        all(sourceColor == 0.0.xxx) || all(sourceColor == 1.0.xxx);
    float outputAuthority = sdrEndpoint ? 0.0 :
        saturate(masterStrength * protection) *
        (1.0 - sourceProtection);
    float3 finalColor = outputAuthority > 0.0
        ? lerp(sourceColor, colorResult, outputAuthority)
        : sourceColor;

    if (OCCULT_RM_67_View == 0)
    {
        if (outputAuthority <= 0.0)
        {
            return float4(sourceColor, 1.0);
        }
        return float4(
            OCCULT_RM_67_ApplyOutputDither(
                finalColor,
                pos.xy,
                outputAuthority),
            1.0);
    }

    float3 debugColor = finalColor;
    if (OCCULT_RM_67_View == 2) debugColor = mudMask.xxx;
    if (OCCULT_RM_67_View == 3) debugColor = invigorateMask.xxx;
    if (OCCULT_RM_67_View == 4) debugColor = localContrast.xxx;
    if (OCCULT_RM_67_View == 5) debugColor = saturate(abs(splitColor - revived) * 6.0);
    if (OCCULT_RM_67_View == 6) debugColor = localPalette;
    if (OCCULT_RM_67_View == 7) debugColor = harmonySupport.xxx;
    if (OCCULT_RM_67_View == 8) debugColor = vibrancyDrive.xxx;
    if (OCCULT_RM_67_View == 9) debugColor = hueMigration.xxx;
    if (OCCULT_RM_67_View == 10) debugColor = pureColorProtection.xxx;
    if (OCCULT_RM_67_View == 11) debugColor = colorVarianceProtection.xxx;
    if (OCCULT_RM_67_View == 12) debugColor = darkProtection.xxx;
    if (OCCULT_RM_67_View == 13) debugColor = lightProtection.xxx;
    if (OCCULT_RM_67_View == 14) debugColor = sourceProtection.xxx;

    debugColor = MIXSR_DebugVisibilityPost(
        debugColor,
        OCCULT_RM_67_DebugPostMode,
        OCCULT_RM_67_DebugExposure,
        OCCULT_RM_67_DebugBias,
        OCCULT_RM_67_DebugContrast,
        OCCULT_RM_67_DebugGamma,
        OCCULT_RM_67_DebugFloor,
        OCCULT_RM_67_DebugThreshold);

    return float4(debugColor, 1.0);
}

technique OCCULT_lazara
< ui_label = "OCCULT lazara"; ui_tooltip = "Dominance-aware vibrant color recovery with an explicit inverted degradation mode. Recovery promotes only observed source or local hue evidence; degradation disables correction and removes chroma while preserving source luma."; >
{
    pass
    {
        VertexShader = PostProcessVS;
        PixelShader = OCCULT_RM_67_PS;
    }
}
