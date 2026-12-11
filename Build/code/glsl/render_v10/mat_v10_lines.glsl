// mat_v10_lines.glsl - render_v10 (v10 · hanging mycelium, docs/td-port-plan-v10.md): every network
// segment is one instance of a 1 x 1 Rectangle SOP (geo_lines). Why GLSL: the two ends of a segment
// live in the data textures (null_seg_*) and a quad has to be stretched BETWEEN them, Line Width px
// wide; TD's instancing can only place a copy at a point. Rectangle corner x (-.5 / +.5) picks the end,
// y (-.5 / +.5) the side.
// The look is the study's line vertex shader (reference/mycelium-3d.html, lineVS + LIGHT, 9 Dec), run
// for this corner's end of the segment. The per-frame state comes from V10Ext through CHOPs on the
// MAT's Arrays page (one sample = one array element); scalars are packed in uG[] (names below).
// Left out (options off in the study's defaults): gradient light, coloured flow light (lights are white).
// The interaction zone (study step 8, 9 Dec) uses the same shader through mat_zone: its segments sit in the
// same data textures after the canvas's (uZone.x = first one, uZone.z = how many) and uZone.y = 1 turns on
// the zone tint (each zone stone colours the threads around it, fading out toward the canvas).
uniform sampler2D sP0, sP1, sD0, sD1, sDA, sG;   // start xyz w0 / end xyz w1 / dist start / dist end / dist at attach / clock u0 u1 2kind+rnd
uniform vec4 uL[21];         // lights: xyz, intensity (0-9 idle, 10-13 stones, 14-17 visitors, 18-20 zone stones)
uniform float uLK[21];       // reach per light (x Light reach; visitors reach wider)
uniform vec4 uRip0[8];       // ripples: origin xyz, age s
uniform float uRipA[8];      // ripple strength (0 = unused)
uniform float uRipL[8];      // ripple reach in m (clear connections: a single touch stays near its stone; 99 = everywhere)
uniform vec4 uStone[4];      // per keystone: held amount, s since touch, ripple amount, growth touch front (m)
uniform vec3 uKCol[4];       // colour per keystone
uniform vec4 uPairs[6];      // per pair: route grown 0-1, route strength, network distance, band weight
uniform float uMeet[6];      // per pair: burst where the two fronts met (clear connections)
uniform float uInv[4];       // per stone: invitation, the untouched stones pulse while another is held (clear connections)
uniform vec4 uG[8];          // packed scalars, see the defines
uniform vec4 uLine;          // x = line width px, y = gain, zw = render resolution px
uniform vec4 uZone;          // x = first segment, y = zone tint on, z = segment count (zone only)
uniform vec3 uZS[3];         // zone stones: xyz
uniform vec3 uZC[3];         // zone stone colours
#define uTime   uG[0].x
#define uR      uG[0].y
#define uAmb    uG[0].z
#define uTail   uG[0].w
#define uDepthR uG[1].x
#define uExp    uG[1].y
#define uVH     uG[1].z
#define uFog    uG[1].w
#define uSway   uG[2].x
#define uTW     uG[2].y
#define uColor  uG[2].z
#define uCReach uG[2].w
#define uGrow   uG[3].x
#define uGCyc   uG[3].y
#define uGAmt   uG[3].z
#define uGSpd   uG[3].w
#define uGGlow  uG[4].x
#define uRipV   uG[4].y
#define uRipW   uG[4].z
#define uRipPush uG[4].w
#define uZR     uG[5].x
#define uZT     uG[5].y
#define uCD2    uG[5].z
#define uClear  uG[6].x     // clear connections 0-1 (11 Dec, client feedback): one touch stays local, a connection looks different
#define uLSig   uG[6].y     // link light
#define uFocus  uG[6].z     // how much the network away from the held stones dims while a connection is live
#define uLinkC  uG[7].xyz   // colour of a connected route

float ripBand(vec3 p, int i){
  if (uRipA[i] <= 0.) return 0.;
  float r = length(p - uRip0[i].xyz), front = uRip0[i].w * uRipV;
  return exp(-pow((r - front) / uRipW, 2.)) * exp(-uRip0[i].w * .4) * uRipA[i] * smoothstep(0., .15, front) * exp(-r / uRipL[i]);
}
// one pass over the ripples: the push that moves the point, and (out) the ripple glow at it
vec3 ripples(vec3 p, out float wave){
  vec3 o = vec3(0.); wave = 0.;
  for (int i = 0; i < 8; i++){ float b = ripBand(p, i); wave += b; if (b > 0.) { vec3 d = p - uRip0[i].xyz; o += (normalize(d + vec3(0., .001, 0.)) * .7 + vec3(0., .5, 0.)) * b; } }
  return o * uRipPush;
}
vec3 sway(vec3 p){
  float hang = clamp((uVH - p.y) / uVH, 0., 1.);
  return p + vec3(sin(uTime * .23 + p.z * 2.3 + p.y * 3.1), 0., sin(uTime * .19 + p.x * 2.1 + p.y * 2.7)) * uSway * hang;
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
float rip(float d, float age, float amp, float hold){
  float front = age * .75;
  float band = exp(-pow((d - front) / .18, 2.)) * exp(-age * .28) * amp * mix(1., exp(-d / .9), uClear);   // clear: the swell stays near the stone
  float flow = hold * exp(-d / .6) * (.7 + .3 * pow(.5 + .5 * sin(d * 5. - uTime * 1.1), 2.));
  return band + flow * 1.2 + hold * .25 * exp(-d / mix(1.6, .6, uClear));
}
float route(float da, float db, vec4 pr, float meet){
  if (pr.y < .001) return 0.;
  float D = pr.z;
  float on = exp(-pow((da + db - D) / .045, 2.));
  float reach = pr.x * D * .5 + .05;
  float grown = smoothstep(reach, reach - .08, min(da, db));
  float pulse = pow(.5 + .5 * sin((da - uTime * .3) * 5.), 3.) + pow(.5 + .5 * sin((db - uTime * .3) * 5.), 3.);
  // clear connections: packets of light travelling both ways between the two stones (0.8 m apart), and a burst where the fronts met
  float pk = pow(.5 + .5 * sin((da - uTime * .35) * 7.85), 10.) + pow(.5 + .5 * sin((db - uTime * .35) * 7.85), 10.);
  float mb = exp(-pow((da - db) / .3, 2.)) * meet * 2.5;
  return on * grown * pr.y * mix(1. + .6 * pulse, .7 + 2.4 * pk + mb, uClear);
}

#ifdef TD_VERTEX_SHADER
out V { vec3 c; } oV;
void main(){
  if (uZone.y > .5 && float(TDInstanceID()) >= uZone.z) { gl_Position = vec4(2., 2., 2., 1.); oV.c = vec3(0.); return; }   // no zone network
  int id = TDInstanceID() + int(uZone.x);
  int w = textureSize(sP0, 0).x;
  ivec2 tc = ivec2(id % w, id / w);
  if (tc.y >= textureSize(sP0, 0).y) { gl_Position = vec4(2., 2., 2., 1.); oV.c = vec3(0.); return; }   // a network swap in progress
  vec4 A = texelFetch(sP0, tc, 0), B = texelFetch(sP1, tc, 0);
  vec3 corner = TDPos();
  bool endB = corner.x > 0.;
  // the two ends, as the study moves its vertices: sway, then the ripple's push. Each end is swayed once;
  // this corner's own end gets one ripple pass for both its push and its glow (wave), the other end only its push
  vec3 own = endB ? sway(B.xyz) : sway(A.xyz), oth = endB ? sway(A.xyz) : sway(B.xyz);
  float wave, waveOth;
  vec3 p = own + ripples(own, wave);
  oth += ripples(oth, waveOth);
  vec3 pa = endB ? oth : p, pb = endB ? p : oth;
  vec4 ca = TDWorldToProj(vec4(pa, 1.)), cb = TDWorldToProj(vec4(pb, 1.));
  vec2 sa = ca.xy / ca.w * uLine.zw * .5, sb = cb.xy / cb.w * uLine.zw * .5;
  vec2 dir = sb - sa; dir = length(dir) > 1e-4 ? normalize(dir) : vec2(1., 0.);
  vec4 cp = endB ? cb : ca;
  cp.xy += vec2(-dir.y, dir.x) * corner.y * uLine.x / (uLine.zw * .5) * cp.w;
  gl_Position = cp;

  // ---- the study's lineVS for this end
  vec4 dist = endB ? texelFetch(sD1, tc, 0) : texelFetch(sD0, tc, 0);
  vec4 g4 = texelFetch(sG, tc, 0);
  float wt = endB ? B.w : A.w;
  float kind = g4.w >= 2. ? 1. : 0.;
  float rnd = g4.w - kind * 2.;              // packed as 2 x kind + rnd (rnd < 1)
  vec3 gro = vec3(g4.x, endB ? g4.z : g4.y, kind);
  vec4 dat = kind > .5 ? texelFetch(sDA, tc, 0) : dist;

  float lc = lightAt(p);
  float shade = .55 + .9 * rnd;
  vec4 uHold = vec4(uStone[0].x, uStone[1].x, uStone[2].x, uStone[3].x);
  vec4 uAge  = vec4(uStone[0].y, uStone[1].y, uStone[2].y, uStone[3].y);
  vec4 uRp   = vec4(uStone[0].z, uStone[1].z, uStone[2].z, uStone[3].z);
  vec4 uGT   = vec4(uStone[0].w, uStone[1].w, uStone[2].w, uStone[3].w);
  float sig = rip(dist.x, uAge.x, uRp.x, uHold.x) + rip(dist.y, uAge.y, uRp.y, uHold.y)
            + rip(dist.z, uAge.z, uRp.z, uHold.z) + rip(dist.w, uAge.w, uRp.w, uHold.w);
  float link = route(dist.x, dist.y, uPairs[0], uMeet[0]) + route(dist.x, dist.z, uPairs[1], uMeet[1]) + route(dist.x, dist.w, uPairs[2], uMeet[2])
             + route(dist.y, dist.z, uPairs[3], uMeet[3]) + route(dist.y, dist.w, uPairs[4], uMeet[4]) + route(dist.z, dist.w, uPairs[5], uMeet[5]);
  sig += dot(vec4(uInv[0], uInv[1], uInv[2], uInv[3]), exp(-dist / .3));   // clear: the untouched stones invite (a soft pulse at their base)
  // colour: each stone tints the network around it, fading to white with the network distance
  vec4 kw = exp(-dist / uCReach);
  vec3 tint = uKCol[0] * kw.x + uKCol[1] * kw.y + uKCol[2] * kw.z + uKCol[3] * kw.w;
  float ksum = kw.x + kw.y + kw.z + kw.w;
  vec3 vCol = mix(vec3(1.), tint / max(ksum, 1e-4), clamp(ksum, 0., 1.) * uColor);
  if (uZone.y > .5) {          // zone colour: each zone stone tints the threads around it, fading out toward the canvas
    vec2 q0 = p.xz - uZS[0].xz, q1 = p.xz - uZS[1].xz, q2 = p.xz - uZS[2].xz;
    vec3 zw = exp(-vec3(dot(q0, q0), dot(q1, q1), dot(q2, q2)) / (uZR * uZR));
    float zsum = zw.x + zw.y + zw.z;
    vec3 zt = (uZC[0] * zw.x + uZC[1] * zw.y + uZC[2] * zw.z) / max(zsum, 1e-4);
    vCol = mix(vCol, zt, clamp(zsum, 0., 1.) * uZT * uColor * smoothstep(uCD2 + .2, uCD2 + 1.2, p.z));
  }
  float nearHeld = clamp(dot(uHold, exp(-dist / .5)), 0., 1.);   // focus dims the network away from the held stones only
  vec3 rgb = uExp * wt * (vCol * (uAmb + sig * uTW * .55 + wave * uTW * 1.8) + lc * vCol * shade * .55) * (1. - uFocus * (1. - nearHeld))
           + uExp * wt * mix(vCol, uLinkC, uClear) * link * uTW * .55 * mix(1., uLSig, uClear);   // a connected route: its own colour (clear)

  // growth (fourth take): main strands and roots grow out from their stone and draw back; fine
  // hyphae fade in once the front has passed where they hang off, and out before it draws back
  float cyc = uGCyc * (.75 + .5 * fract(gro.x * 7.13));
  float ph = fract(uTime / cyc + gro.x * 13.7);
  float tg = clamp(.38 / uGSpd, .04, .6), tb = clamp(.29 / uGSpd, .03, .34);
  float F = 1.08 * smoothstep(0., tg, ph) * (1. - smoothstep(.95 - tb, .95, ph));
  float still = step(uGAmt, fract(gro.x * 37.13));
  F = mix(F, 1.2, still);
  float uu = gro.y * (.95 + .1 * rnd);
  float lifeM = smoothstep(F, F - .025, uu);
  float lifeH = smoothstep(gro.y + .03, gro.y + .16, F);
  float life = mix(lifeM, lifeH, gro.z);
  float gw = .02 * (.6 + .6 * uGGlow);
  float tipG = exp(-pow((F - uu) / gw, 2.)) * (1. - smoothstep(tg * .8, tg, ph)) * step(ph, tg) * (1. - gro.z) * (1. - still) * .7 * uGGlow;
  // touch: held stones grow their bands toward the other stones (only the bands between held stones)
  vec4 dq = mix(dist, dat, gro.z);
  vec4 dT = dq * (.88 + .24 * rnd);
  vec4 gT = smoothstep(uGT, uGT - mix(.03, .2, gro.z), dT);
  float o0 = exp(-pow((dq.x + dq.y - uPairs[0].z) / .06, 2.)) * uPairs[0].w, o1 = exp(-pow((dq.x + dq.z - uPairs[1].z) / .06, 2.)) * uPairs[1].w,
        o2 = exp(-pow((dq.x + dq.w - uPairs[2].z) / .06, 2.)) * uPairs[2].w, o3 = exp(-pow((dq.y + dq.z - uPairs[3].z) / .06, 2.)) * uPairs[3].w,
        o4 = exp(-pow((dq.y + dq.w - uPairs[4].z) / .06, 2.)) * uPairs[4].w, o5 = exp(-pow((dq.z + dq.w - uPairs[5].z) / .06, 2.)) * uPairs[5].w;
  gT *= vec4(max(o0, max(o1, o2)), max(o0, max(o3, o4)), max(o1, max(o3, o5)), max(o2, max(o4, o5)));
  float touchG = max(max(gT.x, gT.y), max(gT.z, gT.w));
  float grown = max(life, touchG);
  rgb = mix(rgb, rgb * grown + uExp * vCol * tipG * (1. - touchG) * .8 * max(wt, .3), uGrow);
  rgb *= mix(1. - uFog, 1., smoothstep(0., uVH, p.y));   // depth: low threads dimmer
  rgb *= uLine.y;
  oV.c = (any(isnan(rgb)) || any(isinf(rgb))) ? vec3(0.) : min(rgb, vec3(50.));
}
#endif

#ifdef TD_PIXEL_SHADER
in V { vec3 c; } iV;
layout(location = 0) out vec4 oColor;
void main(){
  TDCheckDiscard();
  vec3 c = min(iV.c, vec3(3.)); float m = max(c.r, max(c.g, c.b));
  if (m <= 0.) discard;
  oColor = TDOutputSwizzle(vec4(mix(c / max(1., m), c, .12), 1.));   // bright parts keep their hue
}
#endif
