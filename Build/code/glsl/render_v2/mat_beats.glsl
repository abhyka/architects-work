// mat_beats.glsl - beat sprouts as line segments (render_v2/geo_beats).
// One instance per segment of null_out_beat_*; each sprout has its own clock g in the texture
// buffer uBeats (op.Growth null_out_beats, -1 = not active): a point shows once g >= its
// birth (birth 0 = the beat's point), as the prototype's touchNet meshes drawn with uGrow = g.
// The signal of the latest beat starts at its point: G = birth for that sprout.
#include "v2_common"
uniform sampler2D sBeatA, sBeatB, sBeatC;
uniform samplerBuffer uBeats;
uniform float uSigBeat;         // sprout index the current signal came from (-1 = none)

#ifdef TD_VERTEX_SHADER
out V { vec3 col; float a; } oV;
void main() {
    int i = TDInstanceID();
    bool e = TDPos().x > .5;
    vec4 P = e ? texelFetch(sBeatB, TexAt(i), 0) : texelFetch(sBeatA, TexAt(i), 0);
    vec4 C = texelFetch(sBeatC, TexAt(i), 0);            // level, seed, kind, sprout index
    float g = texelFetch(uBeats, int(C.w + .5)).x;
    float aG = abs(C.w - uSigBeat) < .5 ? P.w : -1e4;
    vec3 p = Scatter(P.xyz, C.x, C.y, C.z);
    float vis, dz;
    Shade(g - P.w, C.x, C.z, aG, 1., p, oV.col, oV.a, vis, dz);
    gl_Position = (P.w > 1e8 || g < 0.) ? vec4(2., 2., 2., 1.) : TDWorldToProj(vec4(p, 1.));
}
#endif

#ifdef TD_PIXEL_SHADER
in V { vec3 col; float a; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    oColor = TDOutputSwizzle(vec4(iV.col * iV.a, iV.a));
}
#endif
