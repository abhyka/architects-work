// mat_ringdots.glsl - flower dots on the feet rings (render_feet/geo_ringdots); same slots and
// clocks as mat_rings.glsl, same dot drawing as mat_dots.glsl.
#include "feet_common"
uniform sampler2D sRingDotsA, sRingDotsC;
uniform samplerBuffer uRingA, uRingB;
uniform vec2 uRingBlock;
uniform float uStrandGain;

#ifdef TD_VERTEX_SHADER
vec3 Place(vec3 l, vec4 S) {
    float c = cos(S.w), s = sin(S.w);
    return vec3(l.x * c + l.z * s, l.y, -l.x * s + l.z * c) + S.xyz;
}
out V { vec3 col; float a; vec2 c; } oV;
void main() {
    int blk = int(uRingBlock.y + .5);
    int i = TDInstanceID();
    int slot = i / blk, local = i - slot * blk;
    vec4 S = texelFetch(uRingA, slot);
    vec4 Q = texelFetch(uRingB, slot);
    int k = int(Q.x + .5) * blk + local;
    vec4 P = texelFetch(sRingDotsA, TexAt(k), 0);      // x y z birth (local)
    vec4 C = texelFetch(sRingDotsC, TexAt(k), 0);      // size, seed, kind, variant
    vec3 p = Scatter(Place(P.xyz, S), C.x, C.y, C.z);
    float dz, vis;
    Shade(Q.y - P.w, C.x, C.z, uStrandGain * Q.z, p, oV.col, oV.a, vis, dz);
    float px = DotSize(C.x, C.z, dz, vis);
    vec4 cp = TDWorldToProj(vec4(p, 1.));
    cp.xy += TDPos().xy * px * 2. / uRes * cp.w;
    oV.c = TDPos().xy;
    gl_Position = (Q.w < .5 || P.w > 1e8 || px <= 0.) ? vec4(2., 2., 2., 1.) : cp;
}
#endif

#ifdef TD_PIXEL_SHADER
in V { vec3 col; float a; vec2 c; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    float a = iV.a * smoothstep(.5, .15, length(iV.c));
    oColor = TDOutputSwizzle(vec4(iV.col * a, a));
}
#endif
