// mat_v10_spores.glsl - render_v10: spores in the air (the study's dustVS / dustFS). One instance of a
// 1 x 1 Rectangle SOP per spore, drawn as a small soft disc of 1-2 px; positions from null_spores
// (2200, the study's mulberry32(99) list), lit by the same lights and ripples as the network.
uniform sampler2D sSp;       // xyz, rnd
uniform vec4 uL[21];
uniform float uLK[21];   // reach per light
uniform vec4 uRip0[8];
uniform float uRipA[8];
uniform vec4 uG[6];
uniform vec4 uLine;          // zw = render resolution px, x = point size px (the study's uPx)
#define uTime   uG[0].x
#define uR      uG[0].y
#define uTail   uG[0].w
#define uDepthR uG[1].x
#define uExp    uG[1].y
#define uVH     uG[1].z
#define uRipV   uG[4].y
#define uRipW   uG[4].z
float ripBand(vec3 p, int i){
  if (uRipA[i] <= 0.) return 0.;
  float r = length(p - uRip0[i].xyz), front = uRip0[i].w * uRipV;
  return exp(-pow((r - front) / uRipW, 2.)) * exp(-uRip0[i].w * .4) * uRipA[i] * smoothstep(0., .15, front);
}
float lightAt(vec3 p){
  float s = 0.;
  for (int i = 0; i < 21; i++){
    if (uL[i].w <= 0.) continue;
    vec3 d = p - uL[i].xyz; float k = 1. + uDepthR * (uVH - uL[i].y), rl = uR * k * uLK[i]; float r2 = dot(d, d) / (rl * rl);
    s += uL[i].w / k * (exp(-r2) + uTail / (1. + r2 * .5));
  }
  return s;
}
#ifdef TD_VERTEX_SHADER
out V { vec3 c; vec2 q; } oV;
void main(){
  int id = TDInstanceID();
  int w = textureSize(sSp, 0).x;
  vec4 s = texelFetch(sSp, ivec2(id % w, id / w), 0);
  float rnd = s.w;
  vec3 p = s.xyz + vec3(sin(uTime * .05 + rnd * 40.), sin(uTime * .037 + rnd * 23.) * .6, cos(uTime * .043 + rnd * 31.)) * .06;
  float rp = 0.; for (int i = 0; i < 8; i++) rp += ripBand(p, i);
  float li = lightAt(p) + rp * 2.5;
  oV.c = vec3(uExp * li * (.15 + .85 * rnd * rnd) * .22);
  vec3 corner = TDPos();
  oV.q = corner.xy;
  vec4 cp = TDWorldToProj(vec4(p, 1.));
  float px = uLine.x * (1. + rnd * 1.2);
  cp.xy += corner.xy * px / (uLine.zw * .5) * cp.w;
  gl_Position = cp;
}
#endif
#ifdef TD_PIXEL_SHADER
in V { vec3 c; vec2 q; } iV;
layout(location = 0) out vec4 oColor;
void main(){
  TDCheckDiscard();
  float a = smoothstep(.5, 0., length(iV.q));
  vec3 c = min(iV.c, vec3(2.)) * a;
  if (max(c.r, max(c.g, c.b)) <= 0.) discard;
  oColor = TDOutputSwizzle(vec4(c, 1.));
}
#endif
