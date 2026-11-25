// mat_bound.glsl - draws the v4 bound particles (prototype BVS): each instance reads its
// state (u along the skeleton + offset), sits between two skeleton points and shows once the
// growth has passed it (bright at the growing tip). Drawn as a point sprite of Size px (the prototype's point); the instanced geometry is one particle point.
#include "v4_common"
uniform sampler2D sState, sPts, sInfo;
uniform float uGrow, uScatter, uTime, uGain, uFog, uSize;
uniform vec3 uH;
uniform vec2 uRes;
uniform vec4 uCam;
#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; } oV;
vec4 S(int i) { return texelFetch(sPts, ivec2(i % 1024, i / 1024), 0); }
vec4 S2(int i) { return texelFetch(sInfo, ivec2(i % 1024, i / 1024), 0); }
void main() {
    int id = TDInstanceID();
    ivec2 ts = textureSize(sState, 0);
    vec4 st = texelFetch(sState, ivec2(id % ts.x, id / ts.x), 0);
    float u = st.x;
    if (u < 0.) { gl_Position = vec4(2., 2., 2., 1.); oV.col = vec3(0.); oV.a = 0.; return; }
    int i = int(u);
    vec4 P2 = S2(i);
    int e = int(P2.x + P2.y) - 1;
    vec4 a = S(i), b = S(min(i + 1, e));
    float f = fract(u);
    vec3 p = mix(a.xyz, b.xyz, f) + st.yzw;
    float age = uGrow - mix(a.w, b.w, f);
    if (uScatter > .001) { vec3 q = p * 1.3 + vec3(0., 0., uTime * .12); p += vec3(snoise(q), snoise(q + 17.1), snoise(q + 31.7)) * uScatter * .7; }
    float dz = -(uTDMats[TDCameraIndex()].cam * vec4(p, 1.)).z;
    float fogk = mix(1., .1, smoothstep(uCam.x - uH.y, uCam.x + uH.y, dz) * uFog);
    float vis = smoothstep(-.03, .05, age), tip = exp(-max(age, 0.) * 5.);
    oV.col = vec3(1.) * (.55 + .45 * P2.z + tip * 1.3);
    oV.a = vis * fogk * uGain * (1. - uScatter * .35) * Alive(age);
    gl_Position = TDWorldToProj(vec4(p, 1.));
    gl_PointSize = uSize;                       // one point sprite per particle (the prototype's points)
}
#endif
#ifdef TD_PIXEL_SHADER
in V { vec3 col; float a; } iV;
layout(location = 0) out vec4 oColor;
void main() { TDCheckDiscard(); oColor = TDOutputSwizzle(vec4(iV.col * iV.a, iV.a)); }
#endif
