// glsl_fl_dye_pixel.glsl  -  fluid / glsl_fl_dye (glslmultiTOP, full resolution)
//
// The DYE is what you see. It is carried by the fluid's velocity (advection) and:
//   R = body dye: added by the drifting stirrers, fills the canvas with deep blue folds
//   G = branch dye: laid down along the growth network, so the currents it pulls read
//       a little lighter, like wakes
// Right on a branch the dye is wiped out, so the network CUTS dark channels through the
// fluid. Everything fades slowly (uDecay) so the canvas never fills up.
//
// Inputs:   0 = previous dye (feedback_dye)    1 = velocity (null_vel, half resolution)
//           2 = growth field (RG flow, BA to nearest branch, m)
// Uniforms: uCanvas (m), uTime (s), uDecay, uBodyDye, uBranchDye, uWall (m)

uniform vec2  uCanvas;
uniform float uTime;
uniform float uDecay;
uniform float uBodyDye;
uniform float uBranchDye;
uniform float uWall;

out vec4 fragColor;

// --- stirrers (keep identical in glsl_fl_vel_pixel.glsl) ---
#define NUM_STIRRERS 4
void Stirrer(int i, float t, vec2 canvas, out vec2 pos, out vec2 dir)
{
    float fi = float(i);
    vec2 q = vec2(sin(t * (0.050 + 0.013 * fi) + fi * 1.7),
                  cos(t * (0.041 + 0.011 * fi) + fi * 2.3));
    pos = canvas * (0.5 + 0.4 * q);
    float a = t * (0.07 + 0.02 * fi) + fi * 2.1;
    dir = vec2(cos(a), sin(a));
}

void main()
{
    vec2 uv     = vUV.st;
    vec2 simTex = uTD2DInfos[1].res.xy;                 // velocity is in simulation pixels
    vec2 v      = texture(sTD2DInputs[1], uv).xy;
    vec2 dye    = texture(sTD2DInputs[0], uv - v * simTex).rg * uDecay;

    vec2 p = uv * uCanvas;
    for (int i = 0; i < NUM_STIRRERS; i++)
    {
        vec2 c, dir;
        Stirrer(i, uTime, uCanvas, c, dir);
        vec2 dd = (p - c) / vec2(0.30, 0.20);
        dye.r += exp(-dot(dd, dd)) * uBodyDye;
    }

    vec4  f     = texture(sTD2DInputs[2], uv);
    float d     = length(f.zw);
    bool  net   = length(f.xy) > 0.05;
    if (net)
    {
        dye.g += uBranchDye * (1.0 - smoothstep(uWall, uWall * 5.0, d));   // wakes along branches
        dye   *= smoothstep(uWall * 0.6, uWall * 2.5, d);                   // carve the channel
    }

    fragColor = TDOutputSwizzle(vec4(clamp(dye, 0.0, 3.0), 0.0, 1.0));
}
