// mat_v9_lines.glsl - render_v9, phase P2 (docs/td-port-plan-v9.md): every network segment is one
// instance of a 1 x 1 Rectangle SOP (geo_lines). Why a shader and not TD instancing: the two ends
// of a segment live in the data textures (null_seg_p0 / null_seg_p1), and a quad has to be
// stretched BETWEEN them with a fixed width in pixels; TD's instance transforms can only place a
// copy at a point. Rectangle corner x (-0.5 / +0.5) picks the end, y (-0.5 / +0.5) the side.
// P2 = static: every link fully grown, strength 1, all five strands and all hyphae visible.
// Brightness by level as in the study: link .3 + .55 w, hypha .55, sub-hypha .34, flower ray .5,
// twig .3; times the study's height fog and line gain. The study draws every line 5 times, half a
// pixel apart (~2 px wide, gain .55 / 1.88 each): the same light per length here is 1.465 x gain,
// spread over Line Width px, so brightness doesn't change with the width. Additive blending.
uniform sampler2D sP0, sP1;   // render_v9 data: start xyz + level / end xyz + seed
uniform vec4 uLine;           // x = line width (px), y = gain (1 = the study), zw = render resolution (px)
uniform vec4 uFog;            // x = |H| (container half-diagonal, m), y = fog amount (study .65)
#ifdef TD_VERTEX_SHADER
out V { float b; } oV;
void main() {
    int id = TDInstanceID();
    int w = textureSize(sP0, 0).x;
    ivec2 c = ivec2(id % w, id / w);
    vec4 A = texelFetch(sP0, c, 0), B = texelFetch(sP1, c, 0);
    vec3 corner = TDPos();
    vec4 ca = TDWorldToProj(vec4(A.xyz, 1.)), cb = TDWorldToProj(vec4(B.xyz, 1.));
    vec2 sa = ca.xy / ca.w * uLine.zw * .5, sb = cb.xy / cb.w * uLine.zw * .5;   // pixels
    vec2 dir = sb - sa;
    dir = length(dir) > 1e-4 ? normalize(dir) : vec2(1., 0.);
    vec2 side = vec2(-dir.y, dir.x) * corner.y * uLine.x;                      // +-0.5 x width
    vec4 cp = corner.x < 0. ? ca : cb;
    cp.xy += side / (uLine.zw * .5) * cp.w;
    gl_Position = cp;
    float lv = A.w;
    float wgt = 1.;                                                            // P2: strength 1
    float y = .5 * (A.y + B.y);                                                // higher = nearer the camera
    float fogk = mix(1., .12, smoothstep(-.9 * uFog.x, .9 * uFog.x, -y) * uFog.y);
    float lb = lv < .5 ? .3 + .55 * wgt : lv < 1.5 ? .55 : lv < 2.2 ? .34 : lv < 2.7 ? .5 : .3;
    oV.b = lb * fogk * uLine.y * 1.465 / max(uLine.x, .5);
}
#endif
#ifdef TD_PIXEL_SHADER
in V { float b; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    oColor = TDOutputSwizzle(vec4(vec3(iV.b), iV.b));
}
#endif
