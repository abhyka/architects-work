// glsl_corridors_pixel.glsl - v4 CORRIDORS mode: cuts the mycelium out of the flow field.
// Input 0: the particle trail image, input 1: the v2 web (lines + flower heads, same camera)
// blurred to Corridor Width, used as a soft mask. Where the web is, the field goes black;
// the corridor walls can get a faint light rim (Edge). In Currents mode it passes through.
uniform float uMode;       // 0 currents (pass through), 1 corridors
uniform vec4 uCut;         // mask gain, softness, edge rim, -
layout(location = 0) out vec4 fragColor;
void main() {
    vec4 f = texture(sTD2DInputs[0], vUV.st);
    if (uMode < .5) { fragColor = TDOutputSwizzle(f); return; }
    float m = dot(texture(sTD2DInputs[1], vUV.st).rgb, vec3(.333)) * uCut.x;
    float cut = smoothstep(.5 - uCut.y, .5 + uCut.y, m);            // 1 inside a corridor
    float rim = (1. - abs(cut * 2. - 1.)) * uCut.z;                    // the corridor wall
    fragColor = TDOutputSwizzle(vec4(f.rgb * (1. - cut) + f.rgb * rim, f.a));
}
