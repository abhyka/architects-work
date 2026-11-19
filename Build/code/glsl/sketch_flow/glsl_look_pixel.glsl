// glsl_look_pixel.glsl  -  sketch_flow / glsl_look (glslmultiTOP, pixel shader)
//
// Final look: turns the accumulated trail brightness (can be far above 1) into a soft image.
//   - Tone map 1 - exp(-v * exposure): faint dust stays visible, dense strands don't blow out.
//   - Faint trails take the accent colour, dense cores go white
//     (black background, white branches, one small blue accent).
//
// Input 0  = null_trail
// Uniforms:  uExposure (Vectors page)   brightness, ~1.5
//            uAccent   (Colors page)    accent colour, blue

uniform float uExposure;
uniform vec4  uAccent;

out vec4 fragColor;

void main()
{
    float v    = texture(sTD2DInputs[0], vUV.st).r;
    float tone = 1.0 - exp(-v * uExposure);
    vec3  col  = mix(uAccent.rgb, vec3(1.0), smoothstep(0.12, 0.65, tone)) * tone;
    fragColor  = TDOutputSwizzle(vec4(col, 1.0));
}
