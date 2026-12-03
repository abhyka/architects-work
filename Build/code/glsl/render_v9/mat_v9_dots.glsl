// mat_v9_dots.glsl - render_v9: flower dots and node dots. One instance of the 1 x 1 Rectangle SOP
// (geo_dots) per point of null_pt_p, drawn as a soft round dot. A shader for the same reason as the
// lines: the position comes from the data texture, per instance.
// Matches the study (V8S + FS): diameter = Res x sqrt(2) x .04 x level / camera distance px,
// clamped to 1..30 px and times the visibility; soft edge smoothstep(.5, .15, r); brightness =
// gain (.55) x the same height fog as the lines.
// P3: a dot appears with its link (anchor reached, hyphae clock past its delay, faded by strength)
// or its node (node alive clock); node dots of keystones grow x1.9 and with a touch (hit) x2.5
// (study: lv *= 1 + isKeystone x .9 + hit x 1.5).
// P4: signal waves as on the lines, a growing-tip glow, and a touched keystone flashes blue
// (acc x hit x 2, study).
uniform sampler2D sPt, sPe;     // data: xyz + size level / link id, s, delay, seed
uniform sampler2D sES, sEG, sNS;  // state: ga gb w h / Ga Gb T df / node x, keystone, hit, G
uniform vec4 uDot;              // x = size scale (1 = study), y = gain (1 = study), z = render resolution (px), w = camera distance (m)
uniform vec4 uFog;              // x = |H| (m), y = fog amount
uniform vec4 uSig;              // signal fronts f0, f1, f2 and amplitude
uniform vec4 uLook;             // x = signal strength (1 = study), y = hyphae brightness (flower dots; 1 = study)
#ifdef TD_VERTEX_SHADER
out V { vec2 q; vec3 c; } oV;
void main() {
    int id = TDInstanceID();
    int w = textureSize(sPt, 0).x;
    ivec2 c = ivec2(id % w, id / w);
    vec4 P = texelFetch(sPt, c, 0), E = texelFetch(sPe, c, 0);
    float lv = P.w, s = E.y, del = E.z;
    int link = int(floor(E.x + .5));
    // 29 Nov (Vulkan device lost after a regrow): never read outside a texture. While a new network
    // loads, instance counts and data / state textures can disagree for a frame (26-36 links per
    // network); such an instance is moved off screen instead.
    if (c.y >= textureSize(sPt, 0).y || (link >= 0 && link >= textureSize(sES, 0).x) || (link < 0 && -link - 1 >= textureSize(sNS, 0).x)) {
        gl_Position = vec4(2., 2., 2., 1.);
        oV.c = vec3(0.);
        oV.q = vec2(0.);
        return;
    }
    float vis, age, G, hit = 0.;
    if (link >= 0) {
        vec4 st = texelFetch(sES, ivec2(link, 0), 0), g = texelFetch(sEG, ivec2(link, 0), 0);
        float T = g.z;
        float fr = max(st.x - s, st.y - (T - s));
        float dd = abs(g.w), sa2 = g.w >= 0. ? s : T - s;
        float dead = dd > 0. ? smoothstep(-.1, 0., sa2 + max(del, 0.) - dd) : 1.;   // 3 Dec: window behind the front (was ahead: the first 10 cm vanished at once)
        dead *= step(1e-5, st.x + st.y);   // off link: hidden
        float ha = st.w - del;
        vis = step(0., fr) * smoothstep(-.02, .05, ha) * smoothstep(.08, .3, st.z) * dead;
        age = ha;
        G = min(g.x + s, g.y + T - s) + max(del, 0.);
    } else {
        vec4 ns = texelFetch(sNS, ivec2(-link - 1, 0), 0);
        age = ns.x - max(del, 0.);
        vis = smoothstep(-.02, .05, age);
        G = ns.w + max(del, 0.);
        if (del < 0.) { lv *= 1. + ns.y * .9 + ns.z * 1.5; hit = ns.z; }    // the node itself
    }
    float dz = uDot.w - P.y;
    float dpx = clamp(uDot.z * 1.4142 * .04 * lv * uDot.x / max(dz, .1), 1., 30.) * vis;   // diameter, px
    vec3 corner = TDPos();
    vec4 cp = TDWorldToProj(vec4(P.xyz, 1.));
    cp.xy += corner.xy * dpx / uDot.z * 2. * cp.w;
    gl_Position = cp;
    oV.q = corner.xy * 2.;
    float fogk = mix(1., .12, smoothstep(-.9 * uFog.x, .9 * uFog.x, -P.y) * uFog.y);
    vec3 acc = vec3(.31, .55, 1.);
    float sg = 0.;
    for (int k = 0; k < 3; k++) { float f = uSig[k]; if (f > 0.) { float q = (G - f) / .35; sg += exp(-q * q) * (1. - .3 * float(k)); } }
    vec3 col = vec3(1. + exp(-max(age, 0.) * 3.) * 1.2) + mix(vec3(1.), acc, .65) * sg * uSig.w * 1.8 * uLook.x + acc * hit * 2.;
    if (link >= 0) col *= uLook.y;                                          // flower dots go with the hyphae
    vec3 cc = col * (vis > 0. ? .55 * uDot.y * fogk * vis : 0.);
    oV.c = (any(isnan(cc)) || any(isinf(cc))) ? vec3(0.) : min(cc, vec3(50.));
}
#endif
#ifdef TD_PIXEL_SHADER
in V { vec2 q; vec3 c; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    float a = smoothstep(1., .3, length(iV.q));
    if (a <= 0. || max(iV.c.r, max(iV.c.g, iV.c.b)) <= 0.) discard;
    oColor = TDOutputSwizzle(vec4(iV.c * a, 1.));
}
#endif
