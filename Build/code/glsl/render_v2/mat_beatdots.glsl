// mat_beatdots.glsl - beat sprout dots: the flower head at the beat's point + flowers on its
// hyphae (render_v2/geo_beatdots). Same clocks as mat_beats.glsl, same dots as mat_dots.glsl.
#include "v2_common"
uniform sampler2D sBeatDotsA, sBeatDotsC;
uniform samplerBuffer uBeats;

#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; vec2 c; } oV;
void main() {
    int i = TDInstanceID();
    vec4 P = texelFetch(sBeatDotsA, TexAt(i), 0);         // x y z birth
    vec4 C = texelFetch(sBeatDotsC, TexAt(i), 0);         // size, seed, kind, sprout index
    float g = texelFetch(uBeats, int(C.w + .5)).x;
    vec3 p = Scatter(P.xyz, C.x, C.y, C.z);
    float dz, vis;
    Shade(g - P.w, C.x, C.z, -1e4, 1., p, oV.col, oV.a, vis, dz);
    float px = DotSize(C.x, C.z, dz, vis);
    vec4 cp = TDWorldToProj(vec4(p, 1.));
    cp.xy += TDPos().xy * px * 2. / uRes * cp.w;
    oV.c = TDPos().xy;
    gl_Position = (P.w > 1e8 || g < 0. || px <= 0.) ? vec4(2., 2., 2., 1.) : cp;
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
