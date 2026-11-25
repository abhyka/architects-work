// glsl_bound_update_pixel.glsl - v4 bound particles (prototype BUPD, without touch slots):
// every texel is one particle riding the skeleton (op.Growth pts + info: links, then
// hyphae). State: u = position along the skeleton (point index + fraction), offset xyz
// around the path (within the strand thickness). Moves 5-19 points/s; young parts
// (age < 1.6) mostly move outward with the growth. u < 0 = respawn at a random point.
// Inputs: 0 state (feedback), 1 pts (x y z birth), 2 info (start, length, weight, G).
#include "v4_common"
uniform float uGrow, uDt, uTime, uTh, uSN;
layout(location = 0) out vec4 fragColor;
vec4 S(int i) { return texelFetch(sTD2DInputs[1], ivec2(i % 1024, i / 1024), 0); }
vec4 S2(int i) { return texelFetch(sTD2DInputs[2], ivec2(i % 1024, i / 1024), 0); }
void main() {
    vec4 st = texelFetch(sTD2DInputs[0], ivec2(gl_FragCoord.xy), 0);
    float u = st.x; vec3 of = st.yzw;
    float h = h1(gl_FragCoord.xy * .53 + .7), h2 = h1(gl_FragCoord.xy * .29 + 3.1);
    // respawn: u < 0, past the end, or the all-zero start state (feedback reset; the
    // Constant TOP that feeds the reset can't hold the prototype's -1)
    if (u < 0. || u >= uSN || st == vec4(0.)) u = h1(gl_FragCoord.xy * .91 + fract(uTime) * 13.) * uSN;
    int i = int(u);
    vec4 P = S2(i);
    float a = P.x, e = P.x + P.y - 1.;
    float b0 = S(i).w, age = uGrow - b0;
    float dir = h < .5 ? 1. : -1.;
    if (age < 1.6 && h2 < .6) { float bn = S(min(i + 1, int(e))).w; dir = bn >= b0 ? 1. : -1.; }
    u += dir * (5. + h2 * 14.) * uDt;
    if (u < a) u = e - .001 - (a - u);
    if (u >= e) u = a + (u - e);
    u = clamp(u, a, e - .001);
    vec3 q = vec3(u * .37, h * 9., uTime * .3);
    of += vec3(snoise(q), snoise(q + 11.3), snoise(q + 23.7)) * uDt * .25;
    float R = uTh * (.45 + .55 * P.z), l = length(of);
    if (l > R) of *= R / l;
    fragColor = TDOutputSwizzle(vec4(u, of));
}
