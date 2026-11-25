// mat_lines.glsl - the idle network as line segments (render_v2/geo_lines).
// One instance per segment of null_out_lines_*; the instanced geometry is a 2-point line
// from x = 0 (segment start) to x = 1 (segment end).
#include "v2_common"
uniform sampler2D sLinesA, sLinesB, sLinesC, sSigLines;

#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; } oV;
void main() {
    int i = TDInstanceID();
    bool e = TDPos().x > .5;
    vec4 P = e ? texelFetch(sLinesB, TexAt(i), 0) : texelFetch(sLinesA, TexAt(i), 0);
    vec4 C = texelFetch(sLinesC, TexAt(i), 0);          // level, seed, kind, anchor
    vec4 Gs = texelFetch(sSigLines, TexAt(i), 0);
    float aG = e ? Gs.y : Gs.x;
    vec3 p = Scatter(P.xyz, C.x, C.y, C.z);
    float vis;
    Shade(uGrow - P.w, C.x, C.z, aG, 1., ViewDepth(p), oV.col, oV.a, vis);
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
