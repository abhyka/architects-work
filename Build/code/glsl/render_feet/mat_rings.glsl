// mat_rings.glsl - feet rings of mycelium around visitors (render_feet/geo_rings).
// RING_SLOTS slots x BLOCK segments; op.Growth null_out_rings_a / _b (texture buffers
// uRingA: x y z angle, uRingB: variant, g, fade, active) place a baked ring variant
// (null_out_ring_*, local: person at 0, front = -z) at a visitor point, turned so its front
// points along their branch. g is the ring's clock: it grows from the back around both
// sides; the branch takes over where the halves meet.
#include "feet_common"
uniform sampler2D sRingA, sRingB, sRingC;
uniform samplerBuffer uRingA, uRingB;
uniform vec2 uRingBlock;          // segments / dots per variant (ring_block)
uniform float uStrandGain;

#ifdef TD_VERTEX_SHADER
vec3 Place(vec3 l, vec4 S) {      // local -> generator: rotate about y, move to the point
    float c = cos(S.w), s = sin(S.w);
    return vec3(l.x * c + l.z * s, l.y, -l.x * s + l.z * c) + S.xyz;
}
out V { vec3 col; float a; } oV;
void main() {
    int blk = int(uRingBlock.x + .5);
    int i = TDInstanceID();
    int slot = i / blk, local = i - slot * blk;
    vec4 S = texelFetch(uRingA, slot);
    vec4 Q = texelFetch(uRingB, slot);               // variant, g, fade, active
    int seg = int(Q.x + .5) * blk + local;
    vec4 PA = texelFetch(sRingA, TexAt(seg), 0), PB = texelFetch(sRingB, TexAt(seg), 0);
    vec4 C = texelFetch(sRingC, TexAt(seg), 0);      // level, seed, kind, variant
    vec3 pa = Scatter(Place(PA.xyz, S), C.x, C.y, C.z), pb = Scatter(Place(PB.xyz, S), C.x, C.y, C.z);
    bool e;
    vec4 cp = LineQuad(pa, pb, e);                   // 3 Dec: Line Width px quad (was a GL line)
    vec4 P = e ? PB : PA;
    vec3 p = e ? pb : pa;
    float vis, dz;
    Shade(Q.y - P.w, C.x, C.z, uStrandGain * Q.z / max(uLineW, 1.), p, oV.col, oV.a, vis, dz);
    gl_Position = (Q.w < .5 || P.w > 1e8) ? vec4(2., 2., 2., 1.) : cp;
}
#endif

#ifdef TD_PIXEL_SHADER
in V { vec3 col; float a; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    oColor = TDOutputSwizzle(vec4(iV.col * iV.a, iV.a));
}
#endif
