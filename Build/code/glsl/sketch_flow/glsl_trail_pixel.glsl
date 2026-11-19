// glsl_trail_pixel.glsl  -  sketch_flow / glsl_trail (glslmultiTOP, pixel shader)
//
// Trails: adds this frame's particles on top of the previous result, which fades a little
// every frame. Moving particles leave streaks, so the flow field and the fibre bundles
// become visible as lines instead of dots.
//
// Inputs:  0 = render_particles (this frame), 1 = feedback_trail (last frame's result)
// Uniforms (Vectors page):  uDecay = how much of last frame survives (0.9 short .. 0.99 long)
// Pixel format: 16-bit float, so trails can build up above 1 without clipping.

uniform float uDecay;

#define IN_NEW  0
#define IN_PREV 1

out vec4 fragColor;

void main()
{
    vec3 fresh = texture(sTD2DInputs[IN_NEW],  vUV.st).rgb;
    vec3 prev  = texture(sTD2DInputs[IN_PREV], vUV.st).rgb;
    fragColor  = TDOutputSwizzle(vec4(prev * uDecay + fresh, 1.0));
}
