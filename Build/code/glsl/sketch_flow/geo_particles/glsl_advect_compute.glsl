// glsl_advect_compute.glsl  -  sketch_flow / geo_particles / glsl_advect (glslPOP, compute)
//
// Moves every particle one step through the flow field each frame.
//   DUST   : away from strands, particles follow curl noise (swirling flow field).
//   STRAND : inside a strand's band, particles flow along the strand (root -> tip) and keep
//            their sideways offset, so a strand reads as a bundle of parallel fibres instead of
//            one hard line. Outside the band they are pulled in only up to the band edge.
//   TIPS   : the guide's strength fades to 0 at every tip, so particles let go there and
//            drift off as dust instead of piling up.
// A small share of particles respawns at a random spot each frame, so the dust never runs out.
// Positions (P) are in METRES on the canvas, z = 0.
//
// glslPOP setup:
//   Output Attributes : P
//   Samplers page     : sampler0name = sGuide, sampler0top = null_guide
//   Vectors page (vec sequence, type float). TD declares these for you, don't redeclare:
//     uCanvasW    7      canvas width  (m)
//     uCanvasH    3      canvas height (m)
//     uDt         absTime.stepSeconds  (expression)
//     uTime       clock in seconds from a Speed CHOP (noise clock)
//     uFrame      absTime.frame        (random seed only)
//     uNoise      0.2    dust swirl speed (m/s)
//     uNoiseScale 1.0    swirl size: higher = smaller swirls
//     uAlong      0.25   flow speed along strands (m/s)
//     uWidth      0.05   half-width of a main strand's fibre bundle (m); branches are thinner
//     uCapture    0.25   strand reach (m): further away = dust
//     uPull       8.0    how fast particles outside a band are drawn to its edge (1/s)
//     uJitter     0.1    sideways wobble inside a bundle (0 = straight fibres)
//     uRespawn    0.01   share of particles re-scattered per frame
//     uOnStrand   0.6    share of re-scattered particles dropped onto a strand
//     uSnap       0.12   only respawn points this close (m) to a strand get dropped onto it.
//                        Keep it small: a big radius funnels whole empty areas onto strand ends.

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

// smooth 3D value noise (x, y = space, z = time)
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

// three octaves, then "curl": rotate the slope 90 degrees -> swirling flow with no sinks
float Fbm(vec3 p)
{
    return ValueNoise(p) + 0.5 * ValueNoise(p * 2.03 + 17.0) + 0.25 * ValueNoise(p * 4.07 + 41.0);
}

vec2 Curl(vec2 p, float t)
{
    const float E = 0.01;
    float nx1 = Fbm(vec3(p + vec2(E, 0.0), t)), nx0 = Fbm(vec3(p - vec2(E, 0.0), t));
    float ny1 = Fbm(vec3(p + vec2(0.0, E), t)), ny0 = Fbm(vec3(p - vec2(0.0, E), t));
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
    // A share (uOnStrand) is dropped straight onto the nearest strand, inside its fibre
    // bundle, so strands stay full instead of draining the dust around them.
    bool outside = any(lessThan(p, vec2(0.0))) || any(greaterThan(p, canvas));
    if (outside || Rand(seed) < uRespawn)
    {
        p = vec2(Rand(seed + 1u), Rand(seed + 2u)) * canvas;
        if (Rand(seed + 3u) < uOnStrand)
        {
            // Try a few random spots and keep the first one close to a strand.
            // Only close spots count: otherwise a big empty area would all land on the
            // same strand piece and burn it white. Close spots are spread evenly along
            // the strands, so every part of the network gets the same supply.
            for (uint t = 0u; t < 6u; t++)
            {
                vec2  c  = vec2(Rand(seed + 10u + t * 2u), Rand(seed + 11u + t * 2u)) * canvas;
                vec4  gs = texture(sGuide, c / canvas);
                float st = length(gs.zw);
                if (st > 0.3 && length(gs.xy) < uSnap)
                {
                    vec2 dir  = gs.zw / st;
                    float off = (Rand(seed + 4u) * 2.0 - 1.0) * uWidth * (0.35 + 0.65 * st);
                    p = c + gs.xy + vec2(-dir.y, dir.x) * off;
                    break;
                }
            }
        }
        P[idx] = vec3(p, 0.0);
        return;
    }

    // Read the guide field at this particle's spot.
    vec4  g        = texture(sGuide, p / canvas);
    vec2  toStrand = g.xy;
    float d        = length(toStrand);
    float strength = length(g.zw);                       // 1 main, less on branches, 0 at tips
    vec2  along    = strength > 1e-4 ? g.zw / strength : vec2(0.0);
    vec2  across   = vec2(-along.y, along.x);

    // How much the strand owns this particle: 1 on it, fading to 0 at uCapture (and at tips).
    float own   = strength * exp(-(d * d) / max(uCapture * uCapture, 1e-6));

    // Band tapers with strength: main strands wide, hairs and tips thin.
    float bandW = uWidth * (0.35 + 0.65 * strength);
    // Pull weakens with strength faster than the flow does, so where a strand fades
    // (thin hairs, tips) particles are no longer drawn in to stall at the band edge.
    vec2  pull  = d > 1e-5 ? (toStrand / d) * max(d - bandW, 0.0) * uPull * strength : vec2(0.0);

    float speedVar = 0.6 + 0.8 * Rand(idx * 7u + 3u);   // fixed per particle: fibres at different speeds
    vec2  curl     = Curl(p * uNoiseScale, uTime * 0.15);

    vec2 dustVel   = curl * uNoise;
    vec2 strandVel = along * uAlong * speedVar
                   + across * dot(curl, across) * uNoise * uJitter
                   + pull;

    vec2 vel = mix(dustVel, strandVel, own);

    p += vel * uDt;
    P[idx] = vec3(p, 0.0);
}
