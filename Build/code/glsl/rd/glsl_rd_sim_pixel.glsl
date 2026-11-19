// glsl_rd_sim_pixel.glsl  -  rd / glsl_rd_sim (glslmultiTOP, pixel shader, several passes per frame)
//
// REACTION-DIFFUSION (Gray-Scott). Two virtual chemicals, A and B, live in every pixel.
//   A is "food": it spreads and is refilled at rate FEED.
//   B eats A to make more B (A + 2B -> 3B) and is removed at rate KILL.
// Both spread to their neighbours (diffusion; A spreads twice as fast as B).
// Depending on FEED and KILL the result settles into labyrinth stripes, into spots,
// or dies out. We don't set FEED/KILL once: the growth network sets them per pixel:
//   on / near branches   -> stripes   (dense labyrinth)
//   edge of the reach    -> spots     (the ring-dots at the edge of a patch)
//   far from branches    -> dies out  (black voids)
// So the pattern spreads where the network grows and retreats where it dies back.
//
// The FLOW FIELD makes diffusion anisotropic: chemicals spread more easily along the
// flow than across it, so the stripes line up with the flow (fingerprint-like combing).
// A tiny drift along the flow keeps the pattern slowly moving.
//
// State (32-bit float): R = A, G = B. One pass = one simulation step.
// Inputs:  0 = previous state (feedback_rd on the first pass, the previous pass after that)
//          1 = growth field (RG flow vector, BA vector to nearest branch, metres)
// Uniforms (Vectors page):
//   uCanvas    canvas size in metres                       7 3
//   uSpread    how far from a branch the pattern lives (m)  0.35
//   uAniso     0 = round, 0.8 = strongly combed along flow   0.6
//   uDrift     pattern drift along the flow, pixels / step   0.02
//   uSeed      random seed (frame number)                   absTime.frame
//   uReset     1 for one frame to wipe the canvas           0

uniform vec2  uCanvas;
uniform float uSpread;
uniform float uAniso;
uniform float uDrift;
uniform float uSeed;
uniform float uReset;

#define IN_STATE 0
#define IN_FIELD 1

const float DA = 1.0;
const float DB = 0.5;

// (feed, kill) presets from the Gray-Scott parameter map. Feed stays ~constant and kill
// rises from core to edge: fingerprint stripes -> spots -> nothing.
// (0.0545, 0.062) was tried for the core but can fill solid along strong branches.
const vec2 STRIPES = vec2(0.0370, 0.0600);
const vec2 SPOTS   = vec2(0.0367, 0.0649);
const vec2 DEAD    = vec2(0.0200, 0.0750);

out vec4 fragColor;

float Hash(vec2 p, float s)
{
    vec3 q = fract(vec3(p.xyx) * 0.1031 + s * 0.0137);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

vec2 S(vec2 uv) { return texture(sTD2DInputs[IN_STATE], uv).rg; }

void main()
{
    vec2 uv    = vUV.st;
    vec2 texel = uTD2DInfos[IN_STATE].res.xy;       // 1 / width, 1 / height

    if (uReset > 0.5)
    {
        fragColor = TDOutputSwizzle(vec4(1.0, 0.0, 0.0, 1.0));
        return;
    }

    // --- what the network says about this spot ---
    vec4  f     = texture(sTD2DInputs[IN_FIELD], uv);
    vec2  flow  = f.xy;
    float d     = length(f.zw);
    float life  = exp(-d / max(uSpread, 1e-3));      // 1 on a branch, fading with distance

    // Zones must be wider than one stripe wavelength, or no stripe fits and the zone
    // settles into a flat grey band. So stripes cover everything above life 0.55
    // (no narrow "core" zone right on the branch), spots the band below it.
    vec2 fk = life > 0.35 ? mix(SPOTS, STRIPES, smoothstep(0.35, 0.55, life))
                          : mix(DEAD,  SPOTS,   smoothstep(0.12, 0.35, life));
    float feed = fk.x;
    float kill = fk.y;

    // --- slow drift along the flow: read the state from slightly upstream ---
    float fl  = length(flow);
    vec2  dir = fl > 1e-4 ? flow / fl : vec2(1.0, 0.0);
    vec2  c   = uv - flow * uDrift * texel;

    // --- diffusion: the classic 3x3 Gray-Scott Laplacian (exact pixel reads) ---
    // centre -1, sides 0.2, corners 0.05. At uAniso = 0 this is textbook Gray-Scott.
    vec2 s0 = S(c);
    vec2 sx0 = S(c + vec2(-texel.x, 0.0)), sx1 = S(c + vec2(texel.x, 0.0));
    vec2 sy0 = S(c + vec2(0.0, -texel.y)), sy1 = S(c + vec2(0.0, texel.y));
    vec2 d00 = S(c + vec2(-texel.x, -texel.y)), d11 = S(c + vec2(texel.x, texel.y));
    vec2 d01 = S(c + vec2(-texel.x, texel.y)),  d10 = S(c + vec2(texel.x, -texel.y));
    vec2 lap = 0.2 * (sx0 + sx1 + sy0 + sy1) + 0.05 * (d00 + d11 + d01 + d10) - s0;

    // --- combing: move a little diffusion from across the flow to along it ---
    // Built from the same exact pixel reads (no bilinear blur, which silently weakens
    // diffusion in diagonal directions). Second derivatives along x, y and the diagonal
    // give the directional second derivative along dir and across it.
    vec2  dxx = sx0 + sx1 - 2.0 * s0;
    vec2  dyy = sy0 + sy1 - 2.0 * s0;
    vec2  dxy = 0.25 * (d11 + d00 - d01 - d10);
    vec2  along  = dir.x * dir.x * dxx + 2.0 * dir.x * dir.y * dxy + dir.y * dir.y * dyy;
    vec2  across = dir.y * dir.y * dxx - 2.0 * dir.x * dir.y * dxy + dir.x * dir.x * dyy;
    float a = clamp(uAniso, 0.0, 0.9) * clamp(fl, 0.0, 1.0);
    lap += 0.25 * a * (along - across);

    float A = s0.r;
    float B = s0.g;
    float r = A * B * B;
    A += DA * lap.r - r + feed * (1.0 - A);
    B += DB * lap.g + r - (kill + feed) * B;

    // --- seeding: once per frame, drop a few small discs of B where the pattern can live.
    // A single pixel is too small (it diffuses away); a ~3 px disc reliably takes hold.
    if (uTDPass == 0 && life > 0.45)
    {
        vec2 cell = floor(gl_FragCoord.xy / 8.0);
        if (Hash(cell, uSeed) < 0.0004 && distance(gl_FragCoord.xy, cell * 8.0 + 4.0) < 3.0)
        {
            A = 0.5;
            B = 0.25;
        }
    }

    fragColor = TDOutputSwizzle(vec4(clamp(A, 0.0, 1.0), clamp(B, 0.0, 1.0), life, 1.0));
}
