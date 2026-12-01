// glsl_free_update_pixel.glsl - v4 free particles as CURRENTS (Halim, 25 Nov: "don't clump
// the particles onto the branches, keep the branches as currents they flow in").
// Every texel is one particle drifting on noise through the container. Inside a lane of
// Current Width around a grown, living branch (baked field: vector to the nearest skeleton
// point + its birth / flow direction) it is carried along the branch's growth direction at
// Current Speed (each link flows one way along its whole length, see bake_bank.field),
// with only a gentle drift toward the middle of the lane, never onto the line. At a branch end the current simply runs out, so particles flow on and disperse
// instead of piling up. A share of respawns (Seeding) starts on a living branch so the
// currents stay full. Parts of the web older than their lifetime stop carrying (Alive).
// CORRIDORS mode (Halim, 25 Nov: a full flow field, and the mycelium cuts through the volume
// so the particles flow AROUND it; visual reference: teamLab's flowing particle water):
// a laminar stream crosses the canvas in one direction (Flow Angle, gently bending by
// Meander), entering at the upstream edge and leaving at the other side, so the trails draw
// continuous streamlines. Every grown, living branch is an obstacle: a wall of Corridor Width
// through the whole depth (distance measured from above). Near it most of a particle's motion
// into the wall is turned along it (Corridor Deflect), so the streamlines bend and crowd along
// the mycelium like wood grain around a knot; the rest carries it across (a network of closed
// loops would otherwise trap the flow), and while crossing it is invisible: a dark corridor.
// Obstacles appear as the network grows and dissolve as its parts fade (Alive). Streamlines
// squeezed along a wall can be a little brighter (Corridor Rim).
// CALM mode (Halim, 26 Nov: Refik Anadol's fidelity, monochrome, slow swirls, nothing chaotic):
// a slow divergence-free (curl-noise) flow, so the particles move like an incompressible fluid
// (large slow swirls, no clumps, no holes). Every grown, living branch organises it: near a
// branch the flow turns to run along it (Calm Follow) and cannot cross it, so the network
// shows as silky ribbons inside the calm drift. Particles live Calm Life s (per-particle
// spread) and fade in / out (buffer 1 g), so nothing pops.
// The mycelium is the centre (Halim, 26 Nov): the fluid is lit by its distance to living
// branches (Calm Aura, bright near, Calm Far dim far away), particles linger along branches
// (Calm Linger) so the light gathers in ribbons (Calm Ribbon); the web's own lines are drawn on
// top by render_strands (Web Lines).
// Inputs: 0 state (feedback), 1 field_a, 2 field_b (tiled slices, see v4_common), 3 pts.
// Outputs: buffer 0 = state (x y z life), buffer 1 = brightness on a current / corridor edge
// (r), visibility (g: 0 inside a corridor), direction of motion from above (b, radians).
#include "v4_common"
uniform vec3 uH, uFieldN;
uniform float uDt, uTime, uGrow, uCap, uFS, uTh, uDelay;
uniform vec4 uCurrent;     // speed (m/s), lane width (m), seeding (0..1), skeleton points
uniform float uDrift;      // noise drift (prototype 0.3): high = smoke, low = threads
uniform float uMode;       // 0 currents, 1 corridors
uniform vec4 uCorr;        // corridors: width (m), deflect (0..1), rim, flow speed (m/s)
uniform vec4 uFlow;        // corridors: flow angle (rad, 0 = +z toward the visitors), meander (rad)
uniform vec4 uCalm;        // calm: speed (m/s), swirl size (m), follow (0..1), life (s)
uniform vec4 uCalm2;       // calm: ribbon brightness, aura radius (m), far brightness (0..1), linger (0..1)
uniform vec4 uGather;      // calm, for render_v5 (0 = off, v4 unchanged): x = share of rebirths on a living
                           // branch, y = tube radius (m), z = pull into the tube (1/s)
vec3 Potential(vec3 q) { return vec3(snoise(q), snoise(q + vec3(31.4, 7.1, 2.3)), snoise(q + vec3(-5.7, 19.2, 41.9))); }
vec3 Curl(vec3 q) {                                    // divergence-free: an incompressible flow
    const float e = .08;
    vec3 dx = (Potential(q + vec3(e, 0, 0)) - Potential(q - vec3(e, 0, 0))) / (2. * e);
    vec3 dy = (Potential(q + vec3(0, e, 0)) - Potential(q - vec3(0, e, 0))) / (2. * e);
    vec3 dz = (Potential(q + vec3(0, 0, e)) - Potential(q - vec3(0, 0, e))) / (2. * e);
    return vec3(dy.z - dz.y, dz.x - dx.z, dx.y - dy.x);
}
layout(location = 0) out vec4 fragColor[TD_NUM_COLOR_BUFFERS];
// PCG3D (Jarzynski & Olano 2020): proper per-particle randomness for rebirth positions. The
// old fract(sin()) hash put neighbouring particles' new positions on planes in space, which
// showed as fixed straight streaks once the fill was bright (26 Nov).
uvec3 Pcg3d(uvec3 v) {
    v = v * 1664525u + 1013904223u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    v ^= v >> 16u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    return v;
}
vec3 Rand3(uvec3 v) { return vec3(Pcg3d(v)) * (1. / 4294967295.); }
vec4 S(int i) { return texelFetch(sTD2DInputs[3], ivec2(i % 1024, i / 1024), 0); }
void main() {
    vec4 P = texelFetch(sTD2DInputs[0], ivec2(gl_FragCoord.xy), 0);
    vec3 p = P.xyz; float life = P.w - uDt;
    vec3 uvw = (p + uH) / (2. * uH);
    vec4 A = Field(sTD2DInputs[1], uvw, uFieldN), B = Field(sTD2DInputs[2], uvw, uFieldN);
    float r = length(A.xyz);
    float age = uGrow - A.w;
    float born = smoothstep(uDelay, uDelay + .5, age);
    float th = uTh * (.45 + .55 * B.w);
    float lane = smoothstep(uCurrent.y * (.6 + .4 * B.w), th * .5, r);   // 1 in the middle of the lane
    float cur = uCap * born * Alive(age) * lane;
    vec3 q = p / uFS + vec3(0., 0., uTime * .07);
    vec3 nz = vec3(snoise(q), snoise(q + 17.1), snoise(q + 31.7));
    vec3 flow = normalize(B.xyz + 1e-5) * uCurrent.x * (.7 + .3 * B.w);   // along the growth
    vec3 mid = A.xyz / max(r, 1e-4) * clamp(r - th, 0., .3) * .35;       // gentle, not onto the line
    vec3 v = nz * (uDrift * (1. - .85 * cur) + .035 * uDrift / .3) + cur * (flow + mid);
    float vis = 1., edge = 0.;   // vis: 0 while crossing a corridor
    float wall = 0.;
    float maxLife = uCalm.w * (.6 + .8 * h1(gl_FragCoord.xy * .37));   // calm: per-particle life
    if (uMode > 1.5) {                                 // calm: slow fluid organised by the mycelium
        vec3 q = p / max(uCalm.y, .05) + vec3(0., uTime * .02, uTime * .013);
        v = Curl(q) * uCalm.x * .35;
        v.y *= .6;                                     // flatter: drifts more across than up / down
        float open = uCap * born * Alive(age);
        float W = uCurrent.y * (.6 + .4 * B.w);
        float near = open * smoothstep(W * 3., W, r);
        // the network must not swirl (Halim, 26 Nov: "then it looks like a fluid sim"): in a
        // zone around living branches the flow runs only along them, steady; the swirl lives
        // only in the dark fluid further out
        float still = open * smoothstep(W * 5., W * 1.5, r);
        vec3 n = -A.xyz / max(r, 1e-4);                // away from the branch
        vec3 t = normalize(B.xyz + 1e-5);              // along it, in its growth direction
        // beyond a branch end the nearest branch point lies along the branch, not across it:
        // no steady along-flow there (it drew straight streaks out to the wall from the
        // keystone hubs, which sit at the same place in every network, 26 Nov)
        float pastEnd = smoothstep(.55, .9, abs(dot(n, t)));
        // more reliable (hubs blend several branch directions): if following the branch
        // direction 8 cm takes the particle further from the network, it is leaving it
        vec3 aheadT = p + t * .08;
        float rAhead = length(Field(sTD2DInputs[1], (aheadT + uH) / (2. * uH), uFieldN).xyz);
        pastEnd = max(pastEnd, smoothstep(.01, .05, rAhead - r));
        // a junction (hub): several branches meet at an angle, so the branch direction 8 cm
        // ahead points clearly elsewhere (forwards or backwards). There particles piled up
        // into hot spots and short dashes: no steady flow, no ribbon light, no lingering,
        // and they fade faster, so the slow swirl disperses them (26 Nov)
        vec3 tAh = normalize(Field(sTD2DInputs[2], (aheadT + uH) / (2. * uH), uFieldN).xyz + 1e-5);
        vec3 tBh = normalize(Field(sTD2DInputs[2], (p - t * .08 + uH) / (2. * uH), uFieldN).xyz + 1e-5);
        float junction = open * (1. - smoothstep(.55, .9, min(dot(tAh, t), dot(tBh, t))));
        // a steep (nearly vertical) branch: from above, streaming along it is up / down motion,
        // which perspective draws as a straight line toward the image centre (26 Nov)
        float steep = smoothstep(.45, .8, abs(t.y));
        float off = max(max(pastEnd, junction), steep);
        near *= 1. - off;
        still *= 1. - off;
        // never fully steady: ~15 % of the slow swirl stays everywhere, so no trajectory is
        // ruler-straight (wide steady zones drew straight streaks around hubs, 26 Nov)
        // the currents run 1.6x faster than the swirl around them: in motion the network reads
        // as moving streams in calmer smoke (26 Nov, 'needs more')
        v = mix(v, t * uCalm.x * 1.6 * (1. + .3 * B.w), min(.85, max(near * uCalm.z, still)));
        float vn = dot(v, n);
        if (vn < 0.) v -= n * vn * near;               // slides along, never through
        // v5 step 2 (26 Nov): the mycelium as a sculpture: particles near a living branch are
        // pulled into a tube of Tube Radius around it, then flow along it
        float capture = open * step(.001, uGather.x) * smoothstep(uGather.y * 6., uGather.y * 1.5, r);
        v += (A.xyz / max(r, 1e-4)) * clamp(r - uGather.y, 0., .3) * uGather.z * capture;
        // seen from above in perspective, any up / down motion draws a straight line toward
        // the image centre (a radial streak); with the taller network (2.4 m) that showed as
        // long straight streaks near the edges: damp vertical motion everywhere (26 Nov)
        v.y *= .3;
        v *= 1. - uCalm2.w * near;                     // linger along the branches: light gathers
        // where flows along different branches meet (hubs, branch ends) particles pile up into
        // hot spots / short bright dashes: a stalled or sinking particle fades out fast and is
        // reborn elsewhere (26 Nov)
        float stall = 1. - smoothstep(.15, .5, length(v) / max(uCalm.x, 1e-4));
        // a sink: where the along-branch flows of several branches point into one spot (hubs),
        // particles keep their speed but flip back and forth; look 6 cm ahead: if the branch
        // flow there points back, it is a sink
        vec3 ahead = p + normalize(v + 1e-6) * .06;
        vec3 tA = normalize(Field(sTD2DInputs[2], (ahead + uH) / (2. * uH), uFieldN).xyz + 1e-5);
        float sink = still * (1. - smoothstep(-.2, .5, dot(tA, t)));
        life -= uDt * 6. * max(max(stall, sink), junction);
        cur = near * uCalm2.x;                         // ribbons
        float aura = open * exp(-r / max(uCalm2.y, .01));   // lit by the living network
        vis = smoothstep(0., 1.5, maxLife - life) * smoothstep(0., 2., life)    // fade in / out
            * mix(uCalm2.z, 1., aura);
    } else if (uMode > .5) {                                  // corridors: laminar flow around the mycelium
        float ang = uFlow.x + uFlow.y * snoise(vec3(p.x * .22, p.z * .22, uTime * .015));
        vec2 U = vec2(sin(ang), cos(ang)) * uCorr.w;   // (x, z)
        v = vec3(U.x, 0., U.y) + nz * uDrift * .3;
        float open = uCap * born * Alive(age);
        float W = uCorr.x * (.6 + .4 * B.w);
        vec2 a2 = A.xz; float r2 = length(a2);
        vec2 n2 = -a2 / max(r2, 1e-4);                 // away from the branch, seen from above
        float near = open * smoothstep(W * 2.5, W, r2);
        float vn = dot(v.xz, n2);
        // like grain around a knot: most of the motion into the branch is turned along it
        // (Deflect), the rest still carries the particle across, so nothing gets trapped in
        // the network's closed loops; while crossing the corridor it is invisible
        if (vn < 0.) v.xz -= n2 * vn * near * uCorr.y;
        vis = 1. - open * smoothstep(W * .85, W * .5, r2);
        wall = near * (1. - near) * 4. * uCorr.z;
        cur = 0.;
    }
    p += v * uDt;
    vec2 sd = gl_FragCoord.xy * .013 + fract(uTime * .731) * 91.;
    if (life < 0. || any(greaterThan(abs(p), uH * 1.03))) {
        uvec3 seed = uvec3(uvec2(gl_FragCoord.xy), floatBitsToUint(uTime));
        p = (Rand3(seed) * 2. - 1.) * uH;
        life = 3. + h1(sd + 1.3) * 7.;
        if (uMode > 1.5) life = maxLife;               // calm: own life, full fade-in
        if (uMode > 1.5 && uGather.x > 0. && uCurrent.w > 0.) {   // v5: reborn inside a branch tube
            vec3 rr = Rand3(seed ^ uvec3(911u, 7u, 1301u));
            if (rr.x < uGather.x) {
                vec4 k = S(int(rr.y * uCurrent.w));
                float ka = uGrow - k.w;
                if (ka > 0. && Alive(ka) > .5) {
                    vec3 o = Rand3(seed ^ uvec3(3u, 1709u, 29u)) * 2. - 1.;
                    p = k.xyz + normalize(o + 1e-4) * uGather.y * sqrt(rr.z);
                }
            }
        }
        else if (uMode > .5) {                         // corridors: enter at the upstream edge
            vec2 d = vec2(sin(uFlow.x), cos(uFlow.x));
            vec2 t = (sign(-d) * uH.xz - p.xz) / (-d + sign(-d) * 1e-5);   // ray back to the box
            p.xz -= d * max(min(t.x, t.y), 0.) * .999;
            life = 40.;
        }
        if (uMode < .5 && h1(sd + 5.3) < uCurrent.z && uCurrent.w > 0.) {   // seed on a living branch
            vec4 k = S(int(h1(sd + 9.1) * uCurrent.w));
            float ka = uGrow - k.w;
            if (ka > 0. && Alive(ka) > .5)
                p = k.xyz + (vec3(h1(sd + 2.), h1(sd + 4.), h1(sd + 6.)) - .5) * uCurrent.y;
        }
    }
    float on = cur * (.75 + .25 * B.w) + edge + wall;
    if (uMode > 1.5 && life == maxLife) vis = 0.;      // just respawned: start invisible
    fragColor[0] = TDOutputSwizzle(vec4(p, life));
    // b = direction of motion seen from above (atan of z over x): render_v5 turns its slabs with it
    fragColor[1] = TDOutputSwizzle(vec4(on, vis, atan(v.z, v.x + 1e-6), 1.));
}
