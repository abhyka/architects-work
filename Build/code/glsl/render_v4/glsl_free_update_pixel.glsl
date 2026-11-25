// glsl_free_update_pixel.glsl - v4 free particles (prototype PUPD, v4 settings, no touches):
// every texel is one particle drifting through the container on curl-like noise; near the
// grown network (field: vector to the nearest skeleton point + its birth / flow direction)
// a share of them is pulled onto the strands and flows along them. life runs out ->
// respawn at a random place. State: x y z life.
// Inputs: 0 state (feedback), 1 field_a, 2 field_b (tiled slices, see v4_common).
// Outputs: buffer 0 = state, buffer 1 = brightness on a strand (r), read by mat_free.
#include "v4_common"
uniform vec3 uH, uFieldN;
uniform float uDt, uTime, uGrow, uCap, uFS, uShare, uTh, uDelay;
layout(location = 0) out vec4 fragColor[TD_NUM_COLOR_BUFFERS];   // 0 state, 1 brightness ("on")
void main() {
    vec4 P = texelFetch(sTD2DInputs[0], ivec2(gl_FragCoord.xy), 0);
    vec3 p = P.xyz; float life = P.w - uDt;
    vec3 uvw = (p + uH) / (2. * uH);
    vec4 A = Field(sTD2DInputs[1], uvw, uFieldN), B = Field(sTD2DInputs[2], uvw, uFieldN);
    float r = length(A.xyz);
    float born = smoothstep(uDelay, uDelay + .5, uGrow - A.w);
    float follow = step(h1(gl_FragCoord.xy * .37 + .11), uShare);
    float th = uTh * (.45 + .55 * B.w);
    float cap = uCap * born * follow * smoothstep(th * 5. + .3, th, r);
    vec3 q = p / uFS + vec3(0., 0., uTime * .07);
    vec3 nz = vec3(snoise(q), snoise(q + 17.1), snoise(q + 31.7));
    vec3 tow = A.xyz / max(r, 1e-4) * clamp(r - th * .6, 0., .22) * 3.6;
    float dirs = h1(gl_FragCoord.xy * .71 + .3) < .5 ? 1. : -1.;
    vec3 al = B.xyz * dirs * .22 * smoothstep(th * 2.5, 0., r);
    vec3 v = cap * (tow + al) + nz * (.3 * (1. - .78 * cap) + .035);
    p += v * uDt;
    vec2 sd = gl_FragCoord.xy * .013 + fract(uTime * .731) * 91.;
    if (life < 0. || any(greaterThan(abs(p), uH * 1.03))) {
        p = (vec3(h1(sd), h1(sd + 3.1), h1(sd + 7.7)) * 2. - 1.) * uH;
        life = 3. + h1(sd + 1.3) * 7.;
    }
    // how much this particle rides a grown strand (the prototype computed this in PVS with a
    // second field lookup; done here once, so the draw shader only reads it)
    float on = uCap * born * follow * exp(-max(r - th, 0.) / .05) * (.75 + .25 * B.w);
    fragColor[0] = TDOutputSwizzle(vec4(p, life));
    fragColor[1] = TDOutputSwizzle(vec4(on, 0., 0., 1.));
}
