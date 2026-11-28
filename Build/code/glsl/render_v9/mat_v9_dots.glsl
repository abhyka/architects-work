// mat_v9_dots.glsl - render_v9, phase P2: flower dots and node dots. One instance of the 1 x 1
// Rectangle SOP (geo_dots) per point of null_pt_p, sized in metres by its level (node 2.4,
// keystone 3.4, flowers ~0.7-1.6) and drawn as a soft round dot. A shader for the same reason as
// the lines: the position comes from the data texture, per instance.
uniform sampler2D sPt;        // render_v9 data: xyz + size level
uniform vec4 uDot;            // x = metres per size level, y = gain
#ifdef TD_VERTEX_SHADER
out V { vec2 q; } oV;
void main() {
    int id = TDInstanceID();
    int w = textureSize(sPt, 0).x;
    vec4 P = texelFetch(sPt, ivec2(id % w, id / w), 0);
    vec3 corner = TDPos();
    float r = uDot.x * P.w;
    vec4 cp = TDWorldToProj(vec4(P.xyz, 1.));
    vec4 cx = TDWorldToProj(vec4(P.xyz + vec3(r, 0., 0.), 1.));
    float rc = abs(cx.x / cx.w - cp.x / cp.w);                                // radius in clip units
    cp.xy += corner.xy * 2. * rc * cp.w;
    gl_Position = cp;
    oV.q = corner.xy * 2.;
}
#endif
#ifdef TD_PIXEL_SHADER
in V { vec2 q; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    float a = smoothstep(1., .3, length(iV.q)) * uDot.y;
    if (a <= 0.) discard;
    oColor = TDOutputSwizzle(vec4(vec3(a), a));
}
#endif
