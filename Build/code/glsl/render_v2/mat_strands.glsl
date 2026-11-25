// mat_strands.glsl - live keystone pair strands (render_v2/geo_strands).
// One instance per strand segment (null_out_strand_*); each strand grows from its stones by
// the clocks in op.Growth null_out_strands (texture buffer uStrands: ga, gb, T, strength).
// A point shows where sA <= ga or sB <= gb.
#include "v2_common"
uniform sampler2D sStrandA, sStrandB, sStrandC;
uniform samplerBuffer uStrands;
uniform float uStrandGain;      // strands are single lines among triple-drawn links: lift them

#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; } oV;
void main() {
    int i = TDInstanceID();
    bool e = TDPos().x > .5;
    vec4 P = e ? texelFetch(sStrandB, TexAt(i), 0) : texelFetch(sStrandA, TexAt(i), 0);
    vec4 C = texelFetch(sStrandC, TexAt(i), 0);          // sB0, sB1, strand index, level
    vec4 K = texelFetch(uStrands, int(C.z + .5));        // ga, gb, T, strength
    float sB = e ? C.y : C.x;
    float aA = K.x >= 0. ? K.x - P.w : -1e9;             // birth units since stone a reached here
    float aB = K.y >= 0. ? K.y - sB : -1e9;
    float age = max(max(aA, aB), -1.);
    vec3 p = Scatter(P.xyz, C.w, C.z * .37, 0.);
    float vis;
    Shade(age, C.w, 0., -1e4, uStrandGain, ViewDepth(p), oV.col, oV.a, vis);
    oV.col *= mix(vec3(1.), ACCENT * 1.4, uLook.w);
    gl_Position = P.w > 1e8 ? vec4(2., 2., 2., 1.) : TDWorldToProj(vec4(p, 1.));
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
