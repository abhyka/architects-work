// feet_comp_pixel.glsl - the feet zone comp pass (render_feet/glsl_zone_comp): sharp render + two glow levels,
// soft tone curve (1 - e^-x), light vignette, gamma .9.
// Inputs: 0 render (full res), 1 blur at 1/4, 2 blur at 1/8.
uniform float uGlow;       // .55
uniform float uVignette;   // 1 = the prototype's, 0 = none (floor projection)
layout(location = 0) out vec4 fragColor;
void main() {
    vec2 uv = vUV.st;
    vec3 c = texture(sTD2DInputs[0], uv).rgb
           + (texture(sTD2DInputs[1], uv).rgb * .8 + texture(sTD2DInputs[2], uv).rgb * 1.2) * uGlow;
    c = 1. - exp(-c * 1.15);
    float g = dot(uv - .5, uv - .5);
    c *= 1. - g * .5 * uVignette;
    c = pow(c, vec3(.9));
    fragColor = TDOutputSwizzle(vec4(c, 1.));          // opaque: black background, as the prototype
}
