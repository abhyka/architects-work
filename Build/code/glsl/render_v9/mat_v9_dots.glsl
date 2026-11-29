// mat_v9_dots.glsl - render_v9: flower dots and node dots. One instance of the 1 x 1 Rectangle SOP
// (geo_dots) per point of null_pt_p, drawn as a soft round dot. A shader for the same reason as the
// lines: the position comes from the data texture, per instance.
// Matches the study (V8S + FS): diameter = Res x sqrt(2) x .04 x level / camera distance px,
// clamped to 1..30 px and times the visibility; soft edge smoothstep(.5, .15, r); brightness =
// gain (.55) x the same height fog as the lines.
// P3: a dot appears with its link (anchor reached, hyphae clock past its delay, faded by strength)
// or its node (node alive clock); node dots of keystones grow x1.9 and with a touch (hit) x2.5
// (study: lv *= 1 + isKeystone x .9 + hit x 1.5). Blue touch flash and signals: P4.
uniform sampler2D sPt, sPe;     // data: xyz + size level / link id, s, delay, seed
uniform sampler2D sES, sEG, sNS;  // state: ga gb w h / Ga Gb T df / node x, keystone, hit, G
uniform vec4 uDot;              // x = size scale (1 = study), y = gain (1 = study), z = render resolution (px), w = camera distance (m)
uniform vec4 uFog;              // x = |H| (m), y = fog amount
#ifdef TD_VERTEX_SHADER
out V { vec2 q; float b; } oV;
void main() {
    int id = TDInstanceID();
    int w = textureSize(sPt, 0).x;
    ivec2 c = ivec2(id % w, id / w);
    vec4 P = texelFetch(sPt, c, 0), E = texelFetch(sPe, c, 0);
    float lv = P.w, s = E.y, del = E.z;
    int link = int(floor(E.x + .5));
    float vis;
    if (link >= 0) {
        vec4 st = texelFetch(sES, ivec2(link, 0), 0), g = texelFetch(sEG, ivec2(link, 0), 0);
        float T = g.z;
        float fr = max(st.x - s, st.y - (T - s));
        float dd = abs(g.w), sa2 = g.w >= 0. ? s : T - s;
        float dead = dd > 0. ? smoothstep(0., .1, sa2 + max(del, 0.) - dd) : 1.;
        float ha = st.w - del;
        vis = step(0., fr) * smoothstep(-.02, .05, ha) * smoothstep(.08, .3, st.z) * dead;
    } else {
        vec4 ns = texelFetch(sNS, ivec2(-link - 1, 0), 0);
        vis = smoothstep(-.02, .05, ns.x - max(del, 0.));
        if (del < 0.) lv *= 1. + ns.y * .9 + ns.z * 1.5;                     // the node itself
    }
    float dz = uDot.w - P.y;
    float dpx = clamp(uDot.z * 1.4142 * .04 * lv * uDot.x / max(dz, .1), 1., 30.) * vis;   // diameter, px
    vec3 corner = TDPos();
    vec4 cp = TDWorldToProj(vec4(P.xyz, 1.));
    cp.xy += corner.xy * dpx / uDot.z * 2. * cp.w;
    gl_Position = cp;
    oV.q = corner.xy * 2.;
    float fogk = mix(1., .12, smoothstep(-.9 * uFog.x, .9 * uFog.x, -P.y) * uFog.y);
    oV.b = vis > 0. ? .55 * uDot.y * fogk * vis : 0.;
}
#endif
#ifdef TD_PIXEL_SHADER
in V { vec2 q; float b; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    float a = smoothstep(1., .3, length(iV.q)) * iV.b;
    if (a <= 0.) discard;
    oColor = TDOutputSwizzle(vec4(vec3(a), a));
}
#endif
