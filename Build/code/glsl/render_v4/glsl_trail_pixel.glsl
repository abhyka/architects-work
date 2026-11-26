// glsl_trail_pixel.glsl - v4 trails (prototype: fade the buffer by Trails each frame, then add
// this frame's particles). Inputs: 0 previous trail buffer (feedback), 1 this frame.
// Diffuse (26 Nov): the previous buffer is softened a little every frame, so hundreds of
// thousands of fine parallel trails melt into smoke / ink instead of reading as fur.
uniform float uDecay;
uniform float uDiffuse;    // px of softening per frame (0 = sharp trails, as before)
layout(location = 0) out vec4 fragColor;
void main() {
    vec2 px = uDiffuse / vec2(textureSize(sTD2DInputs[0], 0));
    vec4 prev = texture(sTD2DInputs[0], vUV.st) * .4
              + (texture(sTD2DInputs[0], vUV.st + vec2(px.x, 0.)) + texture(sTD2DInputs[0], vUV.st - vec2(px.x, 0.))
               + texture(sTD2DInputs[0], vUV.st + vec2(0., px.y)) + texture(sTD2DInputs[0], vUV.st - vec2(0., px.y))) * .15;
    vec4 cur = texture(sTD2DInputs[1], vUV.st);
    fragColor = TDOutputSwizzle(prev * uDecay + cur);
}
