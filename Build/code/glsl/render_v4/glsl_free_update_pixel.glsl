// glsl_free_update_pixel.glsl - v4 free particles as CURRENTS (Halim, 25 Nov: "don't clump
// the particles onto the branches, keep the branches as currents they flow in").
// Every texel is one particle drifting on noise through the container. Inside a lane of
// Current Width around a grown, living branch (baked field: vector to the nearest skeleton
// point + its birth / flow direction) it is carried along the branch's growth direction at
// Current Speed (each link flows one way along its whole length, see bake_bank.field),
// with only a gentle drift toward the middle of the lane, never onto the line. At a branch end the current simply runs out, so particles flow on and disperse
// instead of piling up. A share of respawns (Seeding) starts on a living branch so the
// currents stay full. Parts of the web older than their lifetime stop carrying (Alive).
// Inputs: 0 state (feedback), 1 field_a, 2 field_b (tiled slices, see v4_common), 3 pts.
// Outputs: buffer 0 = state (x y z life), buffer 1 = how much it rides a current (r).
#include "v4_common"
uniform vec3 uH, uFieldN;
uniform float uDt, uTime, uGrow, uCap, uFS, uTh, uDelay;
uniform vec4 uCurrent;     // speed (m/s), lane width (m), seeding (0..1), skeleton points
uniform float uDrift;      // noise drift (prototype 0.3): high = smoke, low = threads
layout(location = 0) out vec4 fragColor[TD_NUM_COLOR_BUFFERS];
vec4 S(int i) { return texelFetch(sTD2DInputs[3], ivec2(i % 1024, i / 1024), 0); }
void main() {
    vec4 P = texelFetch(sTD2DInputs[0], ivec2(gl_FragCoord.xy), 0);
    vec3 p = P.xyz; float life = P.w - uDt;
    vec3 uvw = (p + uH) / (2. * uH);
    vec4 A = Field(sTD2DInputs[1], uvw, uFieldN), B = Field(sTD2DInputs[2], uvw, uFieldN);
    float r = length(A.xyz);
    float age = uGrow - A.w;
    float born = smoothstep(uDelay, uDelay + .5, age);
    float th = uTh * (.45 + .55 * B.w);
    float lane = smoothstep(uCurrent.y * (.6 + .4 * B.w), th * .5, r);   // 1 in the middle of the lane
    float cur = uCap * born * Alive(age) * lane;
    vec3 q = p / uFS + vec3(0., 0., uTime * .07);
    vec3 nz = vec3(snoise(q), snoise(q + 17.1), snoise(q + 31.7));
    vec3 flow = normalize(B.xyz + 1e-5) * uCurrent.x * (.7 + .3 * B.w);   // along the growth
    vec3 mid = A.xyz / max(r, 1e-4) * clamp(r - th, 0., .3) * .35;       // gentle, not onto the line
    vec3 v = nz * (uDrift * (1. - .85 * cur) + .035 * uDrift / .3) + cur * (flow + mid);
    p += v * uDt;
    vec2 sd = gl_FragCoord.xy * .013 + fract(uTime * .731) * 91.;
    if (life < 0. || any(greaterThan(abs(p), uH * 1.03))) {
        p = (vec3(h1(sd), h1(sd + 3.1), h1(sd + 7.7)) * 2. - 1.) * uH;
        life = 3. + h1(sd + 1.3) * 7.;
        if (h1(sd + 5.3) < uCurrent.z && uCurrent.w > 0.) {          // seed on a living branch
            vec4 k = S(int(h1(sd + 9.1) * uCurrent.w));
            float ka = uGrow - k.w;
            if (ka > 0. && Alive(ka) > .5)
                p = k.xyz + (vec3(h1(sd + 2.), h1(sd + 4.), h1(sd + 6.)) - .5) * uCurrent.y;
        }
    }
    float on = cur * (.75 + .25 * B.w);
    fragColor[0] = TDOutputSwizzle(vec4(p, life));
    fragColor[1] = TDOutputSwizzle(vec4(on, 0., 0., 1.));
}
