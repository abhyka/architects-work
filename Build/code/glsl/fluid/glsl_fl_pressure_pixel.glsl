// glsl_fl_pressure_pixel.glsl  -  fluid / glsl_fl_pressure (glslmultiTOP, many passes)
//
// FLUID STEP 3 of 4: solve for pressure (Jacobi iteration). Each pass makes every pixel's
// pressure the average of its neighbours minus the divergence; after ~30 passes the
// pressure is close enough to make the fluid (almost) incompressible, which is what
// gives liquid its swirls and folds instead of a smeared push.
// Starts from last frame's pressure (feedback), so fewer passes are needed.
//
// Input 0 = pressure (feedback_pressure on the first pass, the previous pass after that)
// Input 1 = divergence from step 2.   Output R = pressure.

out vec4 fragColor;

void main()
{
    vec2 uv = vUV.st;
    vec2 t  = uTD2DInfos[0].res.xy;
    float l = texture(sTD2DInputs[0], uv - vec2(t.x, 0.0)).x;
    float r = texture(sTD2DInputs[0], uv + vec2(t.x, 0.0)).x;
    float b = texture(sTD2DInputs[0], uv - vec2(0.0, t.y)).x;
    float u = texture(sTD2DInputs[0], uv + vec2(0.0, t.y)).x;
    float div = texture(sTD2DInputs[1], uv).x;
    fragColor = TDOutputSwizzle(vec4(0.25 * (l + r + b + u - div), 0.0, 0.0, 1.0));
}
