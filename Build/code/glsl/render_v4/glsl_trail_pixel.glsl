// glsl_trail_pixel.glsl - v4 trails (prototype: fade the buffer by Trails each frame, then add
// this frame's particles). Inputs: 0 previous trail buffer (feedback), 1 this frame.
uniform float uDecay;
layout(location = 0) out vec4 fragColor;
void main() {
    vec4 prev = texture(sTD2DInputs[0], vUV.st);
    vec4 cur = texture(sTD2DInputs[1], vUV.st);
    fragColor = TDOutputSwizzle(prev * uDecay + cur);
}
