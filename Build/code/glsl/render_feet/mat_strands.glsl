// mat_strands.glsl - live keystone pair strands (render_feet/geo_strands).
// One instance per strand segment (null_out_strand_*); each strand grows from its stones by
// the clocks in op.Growth null_out_strands (texture buffer uStrands: ga, gb, fade, hide).
// A point shows where sA <= ga or sB <= gb.
#include "feet_common"
uniform sampler2D sStrandA, sStrandB, sStrandC;
uniform samplerBuffer uStrands;
uniform samplerBuffer uStrandOff;  // ox, oz, -, -: visitor branch follows its person (whole branch)
uniform float uStrandGain;      // strands are single lines among triple-drawn links: lift them

#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; } oV;
void main() {
    int i = TDInstanceID();
    bool e = TDPos().x > 0.;                             // 3 Dec: Rectangle corner x = end
    vec4 PA = texelFetch(sStrandA, TexAt(i), 0), PB = texelFetch(sStrandB, TexAt(i), 0);
    vec4 P = e ? PB : PA;
    vec4 C = texelFetch(sStrandC, TexAt(i), 0);          // sB0, sB1, strand index, level
    vec4 K = texelFetch(uStrands, int(C.z + .5));        // ga, gb, fade, hide
    float sB = e ? C.y : C.x;
    float aA = K.x >= 0. ? K.x - P.w : -1e9;             // birth units since stone a reached here
    float aB = K.y >= 0. ? K.y - sB : -1e9;
    float age = max(max(aA, aB), -1.);
    if (P.w < K.w) age = -1.;                            // inside a feet ring: hidden
    vec4 O = texelFetch(uStrandOff, int(C.z + .5));
    vec3 qa = PA.xyz, qb = PB.xyz;
    qa.xz += O.xy;                                       // 3 Dec: the whole branch moves with its person
    qb.xz += O.xy;                                       // (was: only the base, fading out over Drag Length)
    vec3 pa = Scatter(qa, C.w, C.z * .37, 0.), pb = Scatter(qb, C.w, C.z * .37, 0.);
    bool eb;
    vec4 cp = LineQuad(pa, pb, eb);                      // 3 Dec: Line Width px quad
    vec3 p = e ? pb : pa;
    float vis, dz;
    Shade(age, C.w, 0., uStrandGain * K.z / max(uLineW, 1.), p, oV.col, oV.a, vis, dz);   // K.z: fade (visitors)
    gl_Position = P.w > 1e8 ? vec4(2., 2., 2., 1.) : cp;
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
