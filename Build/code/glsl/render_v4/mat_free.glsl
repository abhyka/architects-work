// mat_free.glsl - draws the v4 free particles (prototype PVS): faint everywhere, brighter
// where they ride a grown strand (brightness from glsl_free_update); fade in / out with life. Drawn as a point sprite of Size px.
#include "v4_common"
uniform sampler2D sState, sLook;   // state (x y z life) / brightness on a strand (glsl_free_update buffer 1)
uniform float uGain, uFog, uSize;
uniform float uHaze;       // brightness of particles outside the currents (prototype 0.14)
uniform vec3 uH;
uniform vec4 uCam;
#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; } oV;
void main() {
    int id = TDInstanceID();
    ivec2 ts = textureSize(sState, 0);
    ivec2 c = ivec2(id % ts.x, id / ts.x);
    vec4 P = texelFetch(sState, c, 0);
    vec2 look = texelFetch(sLook, c, 0).rg;          // brightness on a current / edge, visibility
    float on = look.r;
    vec3 p = P.xyz;
    float dz = -(uTDMats[TDCameraIndex()].cam * vec4(p, 1.)).z;
    float fogk = mix(1., .1, smoothstep(uCam.x - uH.y, uCam.x + uH.y, dz) * uFog);
    oV.col = vec3(1.) * (uHaze + on * .75);
    oV.a = fogk * smoothstep(0., 1., P.w) * uGain * look.g;    // 0 inside a corridor
    gl_Position = TDWorldToProj(vec4(p, 1.));
    gl_PointSize = uSize;                       // one point sprite per particle (the prototype's points)
}
#endif
#ifdef TD_PIXEL_SHADER
in V { vec3 col; float a; } iV;
layout(location = 0) out vec4 oColor;
void main() { TDCheckDiscard(); oColor = TDOutputSwizzle(vec4(iV.col * iV.a, iV.a)); }
#endif
