#version 330
#extension GL_ARB_separate_shader_objects : require

#ifdef GLINT
#include <minecraft:globals.glsl>
#endif
#include <minecraft:fog.glsl>
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:oit.glsl>

uniform sampler2D Sampler0;

#ifdef GLINT
uniform sampler2D GlintSampler;
#endif

#ifndef OIT_ALPHA_ONLY
layout(location = 0) in float sphericalVertexDistance;
layout(location = 1) in float cylindricalVertexDistance;
#endif
layout(location = 2) in vec4 vertexColor;
#ifndef OIT_ALPHA_ONLY
layout(location = 3) in vec4 lightMapColor;
layout(location = 4) in vec4 overlayColor;
#endif
layout(location = 5) in vec2 texCoord0;
#ifdef GLINT
layout(location = 6) in vec2 texCoordGlint;
#endif

#ifndef OIT_ALPHA_ONLY
layout(location = 0) out vec4 fragColor;
#endif

#ifndef OIT_ALPHA_ONLY
vec4 calculateFinalColor(vec4 color) {
    color.rgb = mix(overlayColor.rgb, color.rgb, overlayColor.a);
    color *= lightMapColor;

    #ifdef GLINT
    vec4 glintColor = GlintAlpha * texture(GlintSampler, texCoordGlint);// Glint color modulator?
    // Matches BlendFuntion.GLINT
    color.rgb += glintColor.rgb * glintColor.rgb;
    #endif

    #ifdef OIT_ACCUMULATE
    color = sampleColorForAccumulation(color);
    vec4 fogColor = vec4(FogColor.rgb * color.a, FogColor.a);
    #else
    vec4 fogColor = FogColor;
    #endif

    return apply_fog(color, sphericalVertexDistance, cylindricalVertexDistance, FogEnvironmentalStart, FogEnvironmentalEnd, FogRenderDistanceStart, FogRenderDistanceEnd, fogColor);
}
#endif

// NU Gundam pack: parts of the piloted unit as seen from its own cockpit
layout(location = 7) flat in float nuHide;

void main() {
    if (nuHide > 0.5) {
        discard;
    }
    vec4 color = texture(Sampler0, texCoord0);
    // NU Gundam pack: straight edges for polygon faces. Alpha stays 0/255 (so the game keeps drawing the mech as solid).
    // The clear texels just outside a face hide the nearest edge line in the low 5 bits of R, G, B
    // (bits 0-2 = 101, 3-7 = distance, 8-14 = inward angle; textures.py edge_pack). The lines of the 3x3 texels
    // around the fragment cut it along the real edge instead of the pixel steps.
    ivec2 nuSize = textureSize(Sampler0, 0);
    ivec2 nuMax = nuSize - 1;
    vec2 nuP = texCoord0 * vec2(nuSize);
    ivec2 nuC = clamp(ivec2(floor(nuP)), ivec2(0), nuMax);
    vec4 nuT0 = texelFetch(Sampler0, nuC, 0);
    bool nuLine = false;
    bool nuOut = false;
    float nuBest = 1e9;
    vec4 nuSolid = vec4(0.0);
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) {
            ivec2 q = clamp(nuC + ivec2(dx, dy), ivec2(0), nuMax);
            vec4 t = texelFetch(Sampler0, q, 0);
            ivec4 b = ivec4(round(t * 255.0));
            vec2 rel = nuP - (vec2(q) + 0.5);
            if (b.a == 0) {
                int v = (b.r & 31) | ((b.g & 31) << 5) | ((b.b & 31) << 10);
                if ((v & 7) == 5) {
                    nuLine = true;
                    float e = -float((v >> 3) & 31) / 31.0 * 2.4;
                    float th = float((v >> 8) & 127) / 128.0 * 6.2831853 - 3.1415927;
                    if (dot(vec2(cos(th), sin(th)), rel) + e <= 0.0) {
                        nuOut = true;
                    }
                }
            } else if (b.a == 255) {
                float l = dot(rel, rel);
                if (l < nuBest) {
                    nuBest = l;
                    nuSolid = t;
                }
            }
        }
    }
    int nuA0 = int(round(nuT0.a * 255.0));
    if (nuLine) {
        if (nuOut || nuBest > 1e8) {
            discard;
        }
        if (nuA0 == 0) {
            color = nuSolid;      // inside the real edge but on a clear texel: take the nearest face texel
        }
        color.a = 1.0;
    } else if (nuA0 == 255) {
        color.a = 1.0;      // opacity from the full-size texture (far away the mipmaps made thin faces see-through)
    } else if (nuA0 == 0) {
        discard;
    } else {
        color.a = nuT0.a;
    }
    #ifdef ALPHA_CUTOUT
    if (!nuLine && color.a < ALPHA_CUTOUT) {
        discard;
    }
    #endif

    color *= vertexColor * ColorModulator;

    #ifdef GLINT
    color.a = max(color.a, GlintAlpha);
    #endif

    #ifdef OIT_ALPHA_ONLY
    executeAlphaOnlyPhase(gl_FragCoord.z, color.a);
    #else
    fragColor = calculateFinalColor(color);
    #endif
}
