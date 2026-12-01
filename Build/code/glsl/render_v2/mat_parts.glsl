// mat_parts.glsl - dust riding the links (render_v2/geo_parts), the prototype's v2 particles.
// One instance per particle (null_out_part_*: path start, path length, u0, speed / offset
// x y z, seed). Stateless: u = (u0 + speed * time) mod (length - 1) along its link in
// null_out_pts; hidden where the link has not grown yet.
#include "v2_common"
uniform sampler2D sPartA, sPartB, sPts;

#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; vec2 c; } oV;
void main() {
    int i = TDInstanceID();
    vec4 A = texelFetch(sPartA, TexAt(i), 0);
    vec4 B = texelFetch(sPartB, TexAt(i), 0);
    int st = int(A.x + .5), n = int(A.y + .5);
    float u = mod(A.z + A.w * uTime, max(float(n - 1), 1.));
    int j = int(floor(u)); float f = u - float(j);
    vec4 P0 = texelFetch(sPts, TexAt(st + j), 0);
    vec4 P1 = texelFetch(sPts, TexAt(st + min(j + 1, n - 1)), 0);
    bool hide = n < 2 || P1.w > uGrow;
    vec3 p = mix(P0.xyz, P1.xyz, f) + B.xyz;
    p = Scatter(p, 0., B.w, 2.);
    float dz, vis;
    Shade(1e9, 0., 2., uLook.z * (.35 + uScatter * .9), p, oV.col, oV.a, vis, dz);
    oV.a *= Alive(uGrow - mix(P0.w, P1.w, f));
    float px = DotSize(0., 2., dz, vis);
    vec4 cp = TDWorldToProj(vec4(p, 1.));
    cp.xy += TDPos().xy * px * 2. / uRes * cp.w;
    oV.c = TDPos().xy;
    gl_Position = hide ? vec4(2., 2., 2., 1.) : cp;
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
