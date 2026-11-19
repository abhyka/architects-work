// glsl_rd_draw_pixel.glsl  -  rd / glsl_rd_draw (glslmultiTOP, pixel shader)
//
// Draws the reaction-diffusion state as white OUTLINES on black:
// a thin line where chemical B crosses a threshold. Stripes become double-lined tubes,
// spots become hollow rings. Line width is constant in pixels because the distance to
// the threshold is divided by how steep B is there.
//
// Input 0 = null_rd_state (R = A, G = B, B = "life" from the network)
// Uniforms (Vectors page):
//   uLevel   threshold on B where the outline sits       0.22
//   uWidth   outline width in pixels                     1.3
//   uFill    faint fill inside the shapes (0 = none)     0.08

uniform float uLevel;
uniform float uWidth;
uniform float uFill;

out vec4 fragColor;

void main()
{
    vec2  uv    = vUV.st;
    vec2  texel = uTD2DInfos[0].res.xy;
    float b     = texture(sTD2DInputs[0], uv).g;
    float bx    = texture(sTD2DInputs[0], uv + vec2(texel.x, 0.0)).g - texture(sTD2DInputs[0], uv - vec2(texel.x, 0.0)).g;
    float by    = texture(sTD2DInputs[0], uv + vec2(0.0, texel.y)).g - texture(sTD2DInputs[0], uv - vec2(0.0, texel.y)).g;
    float grad  = 0.5 * length(vec2(bx, by));                     // change of B per pixel

    float distPx = abs(b - uLevel) / max(grad, 1e-4);              // pixels to the outline
    float line   = 1.0 - smoothstep(0.5 * uWidth, 0.5 * uWidth + 1.0, distPx);
    float fill   = uFill * smoothstep(uLevel, uLevel + 0.1, b);

    float v = max(line, fill);
    fragColor = TDOutputSwizzle(vec4(vec3(v), 1.0));
}
