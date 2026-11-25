// mat_dots.glsl - hub + flower dots (render_v2/geo_dots).
// One instance per dot (null_out_dots_*); the instanced geometry is a 1 x 1 rectangle that
// the vertex shader sizes in pixels (the prototype's point sprites), soft round falloff.
#include "v2_common"
uniform sampler2D sDotsA, sDotsC;

#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; vec2 c; } oV;
void main() {
    int i = TDInstanceID();
    vec4 P = texelFetch(sDotsA, TexAt(i), 0);             // x y z birth
    vec4 C = texelFetch(sDotsC, TexAt(i), 0);             // size, seed, kind, 0
    vec3 p = Scatter(P.xyz, C.x, C.y, C.z);
    float dz, vis;
    Shade(uGrow - P.w, C.x, C.z, 1., p, oV.col, oV.a, vis, dz);
    oV.a *= Alive(uGrow - P.w);
    float px = DotSize(C.x, C.z, dz, vis);
    vec4 cp = TDWorldToProj(vec4(p, 1.));
    cp.xy += TDPos().xy * px * 2. / uRes * cp.w;
    oV.c = TDPos().xy;
    gl_Position = (P.w > 1e8 || px <= 0.) ? vec4(2., 2., 2., 1.) : cp;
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
