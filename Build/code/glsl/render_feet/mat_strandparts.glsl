// mat_strandparts.glsl - dust riding the keystone / visitor strands (render_feet/geo_strandparts),
// like the web's dust (mat_parts.glsl) so strands look like the canvas links.
// 16 slots x PER specks; op.Growth null_out_dust (texture buffer uDust) gives each slot a
// grown strand: start (first main segment), nseg, strand index, active. Specks are
// stateless: u = (u0 + speed * time) mod nseg along the main path (segment j is stored at
// start + 3j); a speck shows only where that point has grown (sA <= ga or sB <= gb).
#include "feet_common"
uniform sampler2D sStrandA, sStrandB, sStrandC;
uniform samplerBuffer uStrands;   // ga, gb, fade, hide per strand
uniform samplerBuffer uDust;      // start, nseg, strand, active per slot
uniform samplerBuffer uStrandOff; // ox, oz, -, - per strand (visitor branch follows, whole)
uniform float uStrandGain;

const int PER = 3000;

#ifdef TD_VERTEX_SHADER
float Hash(float n) { return fract(sin(n * 12.9898 + 78.233) * 43758.5453); }

out V { vec3 col; float a; vec2 c; } oV;
void main() {
    int i = TDInstanceID();
    int slot = i / PER;
    float fi = float(i);
    vec4 D = texelFetch(uDust, slot);
    int st = int(D.x + .5), n = int(D.y + .5);
    vec4 K = texelFetch(uStrands, int(D.z + .5));
    bool hide = D.w < .5 || n < 2;
    float u = mod(Hash(fi) * float(n) + mix(4., 14., Hash(fi + 1.7)) * uTime, float(n - 1));
    int j = int(floor(u)); float f = u - float(j);
    int s = st + 3 * j;
    vec4 A = texelFetch(sStrandA, TexAt(s), 0);
    vec4 B = texelFetch(sStrandB, TexAt(s), 0);
    vec4 C = texelFetch(sStrandC, TexAt(s), 0);
    float sA = mix(A.w, B.w, f), sB = mix(C.x, C.y, f);
    bool grown = ((K.x >= 0. && sA <= K.x) || (K.y >= 0. && sB <= K.y)) && sA >= K.w;
    // offset like the prototype's particles: 70 % within 1.5 cm, the rest 1.5-6 cm
    float r = Hash(fi + 3.1) < .7 ? Hash(fi + 4.3) * .015 : mix(.015, .06, Hash(fi + 5.9));
    vec3 dir = normalize(vec3(Hash(fi + 6.1), Hash(fi + 7.7), Hash(fi + 8.3)) - .5 + 1e-4);
    vec4 O = texelFetch(uStrandOff, int(D.z + .5));
    vec3 p = mix(A.xyz, B.xyz, f) + dir * r;
    p.xz += O.xy;                     // 3 Dec: the whole branch moves with its person
    p = Scatter(p, 0., Hash(fi + 9.1), 2.);
    float dz, vis;
    Shade(1e9, 0., 2., uLook.z * (.35 + uScatter * .9) * uStrandGain * K.z, p, oV.col, oV.a, vis, dz);
    float px = DotSize(0., 2., dz, vis);
    vec4 cp = TDWorldToProj(vec4(p, 1.));
    cp.xy += TDPos().xy * px * 2. / uRes * cp.w;
    oV.c = TDPos().xy;
    gl_Position = (hide || !grown) ? vec4(2., 2., 2., 1.) : cp;
}
#endif

#ifdef TD_PIXEL_SHADER
in V { vec3 col; float a; vec2 c; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    float a = iV.a * smoothstep(.5, .15, length(iV.c));
    oColor = TDOutputSwizzle(vec4(iV.col * a, a));
}
#endif
