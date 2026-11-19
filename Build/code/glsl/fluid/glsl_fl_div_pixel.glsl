// glsl_fl_div_pixel.glsl  -  fluid / glsl_fl_div (glslmultiTOP)
//
// FLUID STEP 2 of 4: divergence = how much fluid flows OUT of each pixel.
// A real liquid can't be squeezed, so step 3 finds a pressure that cancels this.
//
// Input 0 = velocity after step 1.  Output R = divergence.

out vec4 fragColor;

void main()
{
    vec2 uv = vUV.st;
    vec2 t  = uTD2DInfos[0].res.xy;
    float l = texture(sTD2DInputs[0], uv - vec2(t.x, 0.0)).x;
    float r = texture(sTD2DInputs[0], uv + vec2(t.x, 0.0)).x;
    float b = texture(sTD2DInputs[0], uv - vec2(0.0, t.y)).y;
    float u = texture(sTD2DInputs[0], uv + vec2(0.0, t.y)).y;
    fragColor = TDOutputSwizzle(vec4(0.5 * ((r - l) + (u - b)), 0.0, 0.0, 1.0));
}
