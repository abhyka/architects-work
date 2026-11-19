// glsl_fl_vel_pixel.glsl  -  fluid / glsl_fl_vel (glslmultiTOP)
//
// FLUID STEP 1 of 4: move the velocity along itself (advection), then add forces.
//   - the growth network pushes the fluid along its branches (the flow field), so the
//     network stirs the medium and drags currents from the core toward the edges
//   - a few slow STIRRERS drift around the canvas and push the fluid, so it never stops
//   - branches are WALLS: right on a branch the fluid can't move, so it parts around it
// Velocity is in simulation pixels per frame. The canvas is in metres.
//
// Inputs:   0 = previous velocity (feedback_vel)      1 = growth field (RG flow, BA to nearest branch, m)
// Uniforms: uCanvas (m), uTime (s), uForce, uSwirl, uDamp, uWall (m)

uniform vec2  uCanvas;
uniform float uTime;
uniform float uForce;
uniform float uSwirl;
uniform float uDamp;
uniform float uWall;

out vec4 fragColor;

// --- stirrers (keep identical in glsl_fl_dye_pixel.glsl) ---
#define NUM_STIRRERS 4
void Stirrer(int i, float t, vec2 canvas, out vec2 pos, out vec2 dir)
{
    float fi = float(i);
    vec2 q = vec2(sin(t * (0.050 + 0.013 * fi) + fi * 1.7),
                  cos(t * (0.041 + 0.011 * fi) + fi * 2.3));
    pos = canvas * (0.5 + 0.4 * q);                          // roams an oval fitted to the canvas
    float a = t * (0.07 + 0.02 * fi) + fi * 2.1;
    dir = vec2(cos(a), sin(a));
}

void main()
{
    vec2 uv    = vUV.st;
    vec2 texel = uTD2DInfos[0].res.xy;
    vec2 v     = texture(sTD2DInputs[0], uv).xy;

    // advection: what is here now came from upstream
    vec2 va = texture(sTD2DInputs[0], uv - v * texel).xy * uDamp;

    // the network pushes along its branches
    vec4 f = texture(sTD2DInputs[1], uv);
    va += f.xy * uForce;

    // stirrers
    vec2 p = uv * uCanvas;
    for (int i = 0; i < NUM_STIRRERS; i++)
    {
        vec2 c, dir;
        Stirrer(i, uTime, uCanvas, c, dir);
        vec2 dd = (p - c) / vec2(0.45, 0.30);
        va += dir * exp(-dot(dd, dd)) * uSwirl;
    }

    // walls: right on a branch nothing moves (only where there is a network at all)
    if (length(f.zw) < uWall && length(f.xy) > 0.05)
        va = vec2(0.0);

    fragColor = TDOutputSwizzle(vec4(va, 0.0, 1.0));
}
