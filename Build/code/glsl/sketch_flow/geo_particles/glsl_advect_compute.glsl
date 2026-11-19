// glsl_advect_compute.glsl  -  sketch_flow / geo_particles / glsl_advect (glslPOP, compute)
//
// Moves every particle one step through the flow field each frame.
// The growth network DRIVES the motion; the particles just make it visible:
//   FLOW     : follow the field from growth/glsl_field (blended branch directions).
//              Strong next to branches, weaker far away, so the whole canvas flows
//              in the shape of the network instead of particles being stuck to it.
//   GATHER   : a gentle pull toward the nearest branch, strongest close by, so flow
//              lines bunch up along branches without being glued to them.
//   DRIFT    : a faint, very large-scale noise so lines aren't perfectly identical.
//              Kept small on purpose: the algorithms make no swirls, so neither should this.
// A share of particles respawns at a random spot each frame, so trails keep renewing.
// Positions (P) are in METRES on the canvas, z = 0.
//
// glslPOP setup:
//   Output Attributes : P
//   Samplers page     : sampler0name = sGuide, sampler0top = null_guide
//                       (RG = flow vector, BA = vector to nearest branch in metres)
//   Vectors page (vec sequence, type float). TD declares these for you, don't redeclare:
//     uCanvasW    7      canvas width  (m)
//     uCanvasH    3      canvas height (m)
//     uDt         absTime.stepSeconds  (expression)
//     uTime       clock in seconds from a Speed CHOP
//     uFrame      absTime.frame        (random seed only)
//     uFlow       0.35   speed along the field where it is strongest (m/s)
//     uGather     0.8    pull toward the nearest branch (1/s)
//     uGatherR    0.25   how far that pull reaches (m)
//     uDrift      0.03   faint background drift speed (m/s)
//     uDriftScale 0.5    drift size: lower = bigger, calmer
//     uRespawn    0.006  share of particles re-scattered per frame

// ---------- small helpers ----------

uint Hash(uint x)
{
    x ^= x >> 16; x *= 0x7feb352dU;
    x ^= x >> 15; x *= 0x846ca68bU;
    x ^= x >> 16;
    return x;
}

float Rand(uint x) { return float(Hash(x)) * (1.0 / 4294967295.0); }

float Hash31(vec3 p)
{
    p = fract(p * 0.1031);
    p += dot(p, p.zyx + 31.32);
    return fract((p.x + p.y) * p.z);
}

float ValueNoise(vec3 p)
{
    vec3 i = floor(p);
    vec3 f = fract(p);
    vec3 u = f * f * (3.0 - 2.0 * f);
    float n000 = Hash31(i + vec3(0, 0, 0)), n100 = Hash31(i + vec3(1, 0, 0));
    float n010 = Hash31(i + vec3(0, 1, 0)), n110 = Hash31(i + vec3(1, 1, 0));
    float n001 = Hash31(i + vec3(0, 0, 1)), n101 = Hash31(i + vec3(1, 0, 1));
    float n011 = Hash31(i + vec3(0, 1, 1)), n111 = Hash31(i + vec3(1, 1, 1));
    return mix(mix(mix(n000, n100, u.x), mix(n010, n110, u.x), u.y),
               mix(mix(n001, n101, u.x), mix(n011, n111, u.x), u.y), u.z);
}

// curl of one smooth noise octave: gentle, divergence-free drift
vec2 Curl(vec2 p, float t)
{
    const float E = 0.01;
    float nx1 = ValueNoise(vec3(p + vec2(E, 0.0), t)), nx0 = ValueNoise(vec3(p - vec2(E, 0.0), t));
    float ny1 = ValueNoise(vec3(p + vec2(0.0, E), t)), ny0 = ValueNoise(vec3(p - vec2(0.0, E), t));
    return vec2(ny1 - ny0, -(nx1 - nx0)) / (2.0 * E);
}

// ---------- main ----------

void main()
{
    const uint idx = TDIndex();
    if (idx >= TDNumElements())
        return;

    vec2 canvas = vec2(uCanvasW, uCanvasH);
    vec2 p      = TDIn_P().xy;
    uint seed   = idx * 1973u + uint(uFrame) * 9277u + 1u;

    // Respawn: a few random ones each frame, plus anything that left the canvas.
    bool outside = any(lessThan(p, vec2(0.0))) || any(greaterThan(p, canvas));
    if (outside || Rand(seed) < uRespawn)
    {
        p = vec2(Rand(seed + 1u), Rand(seed + 2u)) * canvas;
        P[idx] = vec3(p, 0.0);
        return;
    }

    vec4  g      = texture(sGuide, p / canvas);
    vec2  flow   = g.xy;
    vec2  toNear = g.zw;
    float d      = length(toNear);

    float speedVar = 0.75 + 0.5 * Rand(idx * 7u + 3u);    // fixed per particle
    vec2  gather   = d > 1e-5 ? (toNear / d) * min(d, uGatherR) * exp(-d / max(uGatherR, 1e-3)) * uGather
                              : vec2(0.0);
    vec2  drift    = Curl(p * uDriftScale, uTime * 0.05) * uDrift;

    vec2 vel = flow * uFlow * speedVar + gather + drift;

    p += vel * uDt;
    P[idx] = vec3(p, 0.0);
}
