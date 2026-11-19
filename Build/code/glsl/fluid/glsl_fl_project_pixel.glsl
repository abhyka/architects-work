// glsl_fl_project_pixel.glsl  -  fluid / glsl_fl_project (glslmultiTOP)
//
// FLUID STEP 4 of 4: subtract the pressure slope from the velocity, which removes the
// squeeze and leaves a swirling, liquid-like flow. Branches stay walls.
// The result feeds back as next frame's velocity and moves the dye.
//
// Inputs:  0 = velocity after step 1    1 = pressure (step 3)    2 = growth field
// Uniform: uWall (m)

uniform float uWall;

out vec4 fragColor;

void main()
{
    vec2 uv = vUV.st;
    vec2 t  = uTD2DInfos[1].res.xy;
    float l = texture(sTD2DInputs[1], uv - vec2(t.x, 0.0)).x;
    float r = texture(sTD2DInputs[1], uv + vec2(t.x, 0.0)).x;
    float b = texture(sTD2DInputs[1], uv - vec2(0.0, t.y)).x;
    float u = texture(sTD2DInputs[1], uv + vec2(0.0, t.y)).x;
    vec2  v = texture(sTD2DInputs[0], uv).xy - 0.5 * vec2(r - l, u - b);

    vec4 f = texture(sTD2DInputs[2], uv);
    if (length(f.zw) < uWall && length(f.xy) > 0.05)
        v = vec2(0.0);

    // keep it sane: no runaway speeds (pixels per frame)
    float s = length(v);
    if (s > 6.0)
        v *= 6.0 / s;

    fragColor = TDOutputSwizzle(vec4(v, 0.0, 1.0));
}
