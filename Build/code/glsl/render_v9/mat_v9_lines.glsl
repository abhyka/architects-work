// mat_v9_lines.glsl - render_v9: every network segment is one instance of a 1 x 1 Rectangle SOP
// (geo_lines). Why a shader and not TD instancing: the two ends of a segment live in the data
// textures (null_seg_p0 / null_seg_p1), and a quad has to be stretched BETWEEN them with a fixed
// width in pixels; TD's instance transforms can only place a copy at a point. Rectangle corner
// x (-0.5 / +0.5) picks the end, y (-0.5 / +0.5) the side.
// P3 (28 Nov): the look follows the network STATE (V9StateExt -> null_edge_state / _edge_signal /
// _node_state), a port of the study's V8S vertex shader, per vertex (= per segment end):
//   link strands  visible up to the grown length fr = max(ga - s, gb - (T - s)), soft over .05
//   hyphae / twigs / flowers  anchor reached and hyphae clock past their delay (h - del > 0),
//                 faded by the link's strength smoothstep(.08, .3, w)
//   die-back      hidden once the front df (from the root end) passes s + delay
//   node-owned    (link id < 0) follow the node's alive clock x
//   strands 1-2   only from strength .22-.5, strands 3-4 from .55-.85
//   brightness    link .3 + .55 w, hypha .55, sub-hypha .34, flower ray .5, twig .3, + growing tip
//                 glow exp(-3 age) x 1.2; times the study's height fog and line gain. The study
//                 draws every line 5 times, half a pixel apart (~2 px, gain .55 / 1.88 each): the
//                 same light per length here is 1.465 x gain spread over Line Width px.
// 29 Nov: an off link (ga = gb = 0) is hidden outright; before, its end vertices (fr = 0) kept
// .28 visibility + tip glow, a bright stub that flashed when a link switched off.
// 30 Nov (reach on a grown network): strands 1-4 of a link are also visible up to its reach
// front (sER: ra from end a, rb from end b), so a touched stone visibly sends new branches
// halfway along links that already exist; the front has the growing-tip glow.
// 29 Nov (Halim: no bold lines): every link strand has the same brightness (was .3 + .55 x strength);
// strength shows as how many of the 5 strands appear, and the networks bake those strands as
// separate branches between the two nodes (network_v9.py spread), not a tight bundle.
// P5 (29 Nov): uLook.x scales the blue waves, uLook.y everything that is not a link strand
// (hyphae, sub-hyphae, flower rays, twigs) - Look page Signal / Hyphae.
// P4 (29 Nov): signal waves. Every vertex knows its distance along the network from the signal's
// source, G = min(Ga + s, Gb + T - s) + delay (node-owned: the node's G + delay); three soft fronts
// (uSig.xyz, width .35) run outward and tint toward the blue accent (.31, .55, 1) x amplitude uSig.w
// (V9StateExt -> table_signal). Additive blending, black background.
uniform sampler2D sP0, sP1, sE, sD;   // data: start xyz + level / end xyz + seed / link, copy, s0, s1 / del0, del1, birth, kind
uniform sampler2D sES, sEG, sNS;      // state: ga gb w h / Ga Gb T df / node x, keystone, hit, G
uniform sampler2D sER;                // reach fronts ra, rb, keystone link 0/1 (30 Nov)
uniform vec4 uKs;                     // keystone links: x = width x, y = brightness x (Look page), z = state clock (s)
uniform vec4 uLine;                   // x = line width (px), y = gain (1 = the study), zw = render resolution (px)
uniform vec4 uFog;                    // x = |H| (container half-diagonal, m), y = fog amount (study .65)
uniform vec4 uSig;                    // signal fronts f0, f1, f2 (birth units, <= 0 = off) and amplitude
uniform vec4 uLook;                   // x = signal strength (1 = study), y = hyphae brightness (1 = study)
#ifdef TD_VERTEX_SHADER
out V { vec3 c; } oV;
void main() {
    int id = TDInstanceID();
    int w = textureSize(sP0, 0).x;
    ivec2 c = ivec2(id % w, id / w);
    vec4 A = texelFetch(sP0, c, 0), B = texelFetch(sP1, c, 0);
    vec4 Ed = texelFetch(sE, c, 0), Dd = texelFetch(sD, c, 0);
    vec3 corner = TDPos();
    bool endB = corner.x > 0.;
    // ---- position: the quad stretched between the two ends, Line Width px wide
    vec4 ca = TDWorldToProj(vec4(A.xyz, 1.)), cb = TDWorldToProj(vec4(B.xyz, 1.));
    vec2 sa = ca.xy / ca.w * uLine.zw * .5, sb = cb.xy / cb.w * uLine.zw * .5;   // pixels
    vec2 dir = sb - sa;
    dir = length(dir) > 1e-4 ? normalize(dir) : vec2(1., 0.);
    // 30 Nov (Halim: keystone connections should pop): the strands of a keystone link are
    // Keystone Width x wider and Keystone Gain x brighter
    int lk = int(floor(Ed.x + .5));
    float ksk = 0.;
    if (lk >= 0 && lk < textureSize(sER, 0).x && (endB ? Dd.y : Dd.x) < 0.) ksk = step(.5, texelFetch(sER, ivec2(lk, 0), 0).z);
    float ksw = mix(1., uKs.x, ksk);
    vec2 side = vec2(-dir.y, dir.x) * corner.y * uLine.x * ksw;                // +-0.5 x width
    vec4 cp = endB ? cb : ca;
    cp.xy += side / (uLine.zw * .5) * cp.w;
    gl_Position = cp;
    // ---- state (the study's V8S), for this end of the segment
    float lv = A.w;
    int link = int(floor(Ed.x + .5));
    // 29 Nov (Vulkan device lost after a regrow): never read outside a texture. While a new network
    // loads, instance counts and data / state textures can disagree for a frame (26-36 links per
    // network); such an instance is moved off screen instead.
    if (c.y >= textureSize(sP0, 0).y || (link >= 0 && link >= textureSize(sES, 0).x) || (link < 0 && -link - 1 >= textureSize(sNS, 0).x)) {
        gl_Position = vec4(2., 2., 2., 1.);
        oV.c = vec3(0.);
        return;
    }
    float cpy = Ed.y;
    float s = endB ? Ed.w : Ed.z;
    float del = endB ? Dd.y : Dd.x;
    float vis, age, wgt, G;
    float rv = 0., rch = 1e3;             // reach: extra strands visible up to the front
    if (link >= 0) {
        vec4 st = texelFetch(sES, ivec2(link, 0), 0), g = texelFetch(sEG, ivec2(link, 0), 0);
        float T = g.z;
        float fr = max(st.x - s, st.y - (T - s));
        wgt = st.z;
        float dd = abs(g.w), sa2 = g.w >= 0. ? s : T - s;
        float dead = dd > 0. ? smoothstep(-.1, 0., sa2 + max(del, 0.) - dd) : 1.;   // 3 Dec: window behind the front (was ahead: the first 10 cm vanished at once)
        dead *= step(1e-5, st.x + st.y);   // an off link (nothing grown) shows nothing, not a stub at its ends
        if (del < 0.) {
            vis = smoothstep(-.02, .05, fr) * dead; age = fr;
            if (link < textureSize(sER, 0).x) {
                vec4 er = texelFetch(sER, ivec2(link, 0), 0);
                rch = max(er.x - s, er.y - (T - s));
                rv = er.x + er.y > 1e-4 ? smoothstep(-.02, .05, rch) : 0.;
            }
        }
        else { float ha = st.w - del; vis = step(0., fr) * smoothstep(-.02, .05, ha) * smoothstep(.08, .3, wgt) * dead; age = ha; }
        G = min(g.x + s, g.y + T - s) + max(del, 0.);
    } else {
        vec4 ns = texelFetch(sNS, ivec2(-link - 1, 0), 0);
        float ha = ns.x - max(del, 0.);
        vis = smoothstep(-.02, .05, ha); age = ha; wgt = 1.;
        G = ns.w + max(del, 0.);
    }
    float y = .5 * (A.y + B.y);                                                // higher = nearer the camera
    float fogk = mix(1., .12, smoothstep(-.9 * uFog.x, .9 * uFog.x, -y) * uFog.y);
    float lb = lv < .5 ? .55 : (lv < 1.5 ? .55 : lv < 2.2 ? .34 : lv < 2.7 ? .5 : .3) * uLook.y;   // link strands: one brightness (29 Nov)
    float cpa = cpy < .5 ? 1. : max(rv, cpy < 2.5 ? smoothstep(.22, .5, wgt) : smoothstep(.55, .85, wgt));
    if (cpy > .5 && rv > 0. && rch < age) age = max(rch, 0.);   // growing-tip glow at the reach front
    // 30 Nov (Halim: "not thicker but more dense, constantly forming and dissolving"): the extra
    // strands of a keystone link (14 of them, baked) each run their own loop while the link is
    // there: grow along the link (from a or b), hold, dissolve from where they started; period
    // 3.5-7 s, own phase -> some forming, some standing, some fading at any moment.
    if (ksk > .5 && cpy > .5 && link >= 0) {
        float T = texelFetch(sEG, ivec2(link, 0), 0).z;
        float h1 = fract(sin(float(link) * 12.9898 + cpy * 78.233) * 43758.5453);
        float h2 = fract(h1 * 91.7 + .13);
        float P = mix(3.5, 7., h2);
        float ph = fract(uKs.z / P + h1);
        float u = (h1 > .5 ? s : T - s) / max(T, 1e-3);                  // 0..1 in its growth direction
        float g = ph / .45 * 1.1;                                         // front: grows over 45 %
        float d = (ph - .6) / .4 * 1.1;                                   // dissolves from its root over the last 40 %
        float lc = smoothstep(-.04, .02, g - u) * smoothstep(-.04, .02, u - d);
        cpa = lc;
        age = min(age, max(g - u, 0.) * 3.);                              // tip glow at the forming front
    }
    float tip = exp(-max(age, 0.) * 3.) * 1.2;
    vec3 acc = vec3(.31, .55, 1.);
    float sg = 0.;
    for (int k = 0; k < 3; k++) { float f = uSig[k]; if (f > 0.) { float q = (G - f) / .35; sg += exp(-q * q) * (1. - .3 * float(k)); } }
    vec3 col = vec3(lb + tip) + mix(vec3(1.), acc, .65) * sg * uSig.w * 1.8 * uLook.x;
    float a = vis * cpa * fogk * uLine.y * 1.465 / max(uLine.x, .5) * mix(1., uKs.y, ksk);
    vec3 cc = col * a;
    oV.c = (any(isnan(cc)) || any(isinf(cc))) ? vec3(0.) : min(cc, vec3(50.));
}
#endif
#ifdef TD_PIXEL_SHADER
in V { vec3 c; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    if (max(iV.c.r, max(iV.c.g, iV.c.b)) <= 0.) discard;
    oColor = TDOutputSwizzle(vec4(iV.c, 1.));
}
#endif
