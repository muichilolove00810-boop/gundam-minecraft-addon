#version 330
#extension GL_ARB_separate_shader_objects : require

#include <minecraft:light.glsl>
#include <minecraft:fog.glsl>
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>
#include <minecraft:sample_lightmap.glsl>

layout(location = 0) in vec3 Position;
layout(location = 1) in vec4 Color;
layout(location = 2) in vec2 UV0;
layout(location = 3) in ivec2 UV1;
layout(location = 4) in ivec2 UV2;
#ifdef GLINT_SPECIAL
layout(location = 5) in vec2 UV3;
#endif
layout(location = 6) in vec3 Normal;

#ifndef OIT_ALPHA_ONLY
uniform sampler2D Sampler1;
uniform sampler2D Sampler2;

layout(location = 0) out float sphericalVertexDistance;
layout(location = 1) out float cylindricalVertexDistance;
#endif
layout(location = 2) out vec4 vertexColor;
#ifndef OIT_ALPHA_ONLY
layout(location = 3) out vec4 lightMapColor;
layout(location = 4) out vec4 overlayColor;
#endif

layout(location = 5) out vec2 texCoord0;
#ifdef GLINT
layout(location = 6) out vec2 texCoordGlint;
#endif

// NU Gundam pack: the tint of a piloted unit holds the part number. A part is discarded only when it lies where the
// cockpit camera would see it (max horizontal distance, min y, max y), so only the pilot in first person loses it.
/*NU_TABLE*/
layout(location = 7) flat out float nuHide;

void main() {
    gl_Position = ProjMat * ModelViewMat * vec4(Position, 1.0);
    nuHide = 0.0;
    vec4 nuColor = Color;
    ivec3 nuTint = ivec3(Color.rgb * 255.0 + 0.5);
    int nuMech = 253 - nuTint.b;
    if (nuMech >= 0 && nuMech < NU_MECHS && nuTint.r > 250 && nuTint.g > 249) {
        int nuPart = (255 - nuTint.g) * 5 + 255 - nuTint.r;
        vec3 nuBox = NU_BOX[nuMech * 30 + nuPart];
        if (nuBox.x != 0.0) {
            nuColor.rgb = vec3(1.0);
            if (nuBox.x > 0.0 && length(Position.xz) < nuBox.x && Position.y > nuBox.y && Position.y < nuBox.z) nuHide = 1.0;
            if (nuBox.x < 0.0 && length(Position) < -nuBox.x) nuHide = 1.0;      // held weapon: only right at the eye
        }
    }

    // shared-engine units: the low 3 bits of each tint channel hold class*30+part (511 = unmarked); a piloted unit is lit
    // with sky 15 / block 2 (or 15 on glowing faces), which keeps ordinary tinted items out
    if (UV2.y == 240 && (UV2.x == 32 || UV2.x == 240)) {
        int msCode = (nuTint.r & 7) + (nuTint.g & 7) * 8 + (nuTint.b & 7) * 64;
        if (msCode < MS_PARTS) {
            vec3 msBox = MS_BOX[msCode];
            if (msBox.x > 0.0 && length(Position.xz) < msBox.x && Position.y > msBox.y && Position.y < msBox.z) nuHide = 1.0;
            if (msBox.x < 0.0 && length(Position) < -msBox.x) nuHide = 1.0;      // held weapon: only right at the eye
        }
    }

    #ifndef OIT_ALPHA_ONLY
    sphericalVertexDistance = fog_spherical_distance(Position);
    cylindricalVertexDistance = fog_cylindrical_distance(Position);
    #endif
    vertexColor = minecraft_mix_light(Light0_Direction, Light1_Direction, Normal, nuColor);
    #ifndef OIT_ALPHA_ONLY
    lightMapColor = sample_lightmap(Sampler2, UV2);
    overlayColor = texelFetch(Sampler1, UV1, 0);
    #endif

    texCoord0 = UV0;
    #ifdef GLINT
    #ifdef GLINT_SPECIAL
    texCoordGlint = (TextureMat * vec4(UV3, 0.0, 1.0)).xy;
    #else
    texCoordGlint = (TextureMat * vec4(UV0, 0.0, 1.0)).xy;
    #endif
    #endif
}
