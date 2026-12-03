// feet_common.glsl - shared code for the feet zone renderer (render_feet), included by every MAT (was v2_common.glsl, 3 Dec).
// Port of the prototype's line / dot shader (reference/volumetric-mycelium.html, VS + FS),
// without its signal waves and accent colour (removed 25 Nov 2026: white only, no pulses).
// All positions are in the generator frame (metres, canvas centred, y up, z = depth).

uniform float uGrow;     // op.Growth null_out_clock grow_t
uniform float uScatter;  // clock scatter (0..1)
uniform float uTime;     // clock time (s, wraps)
uniform vec3  uH;        // container half size (meta_H)
uniform vec2  uRes;      // render resolution (px)
uniform vec4  uLook;     // gain (.5), depth fog (.85), dust (.5), unused
uniform vec4  uCam;      // x = camera distance to the mid plane (perspective / drift: render_feet)
uniform vec2  uLife;     // lifetime, fade length (birth units): the idle web fades out with age
uniform vec4  uSlice;    // set per Render TOP: x = 0 all, 1 near layer, 2 deep layer (Depth Blur)

#ifdef TD_VERTEX_SHADER      // everything below is vertex-stage only
ivec2 TexAt(int i) { return ivec2(i % 1024, i / 1024); }

// simplex noise (prototype NOISE)
vec3 m289(vec3 x){return x-floor(x*(1./289.))*289.;}vec4 m289(vec4 x){return x-floor(x*(1./289.))*289.;}
vec4 perm(vec4 x){return m289(((x*34.)+1.)*x);}vec4 tis(vec4 r){return 1.79284291400159-.85373472095314*r;}
float snoise(vec3 v){const vec2 C=vec2(1./6.,1./3.);const vec4 D=vec4(0.,.5,1.,2.);vec3 i=floor(v+dot(v,C.yyy));vec3 x0=v-i+dot(i,C.xxx);
vec3 g=step(x0.yzx,x0.xyz);vec3 l=1.-g;vec3 i1=min(g.xyz,l.zxy);vec3 i2=max(g.xyz,l.zxy);vec3 x1=x0-i1+C.xxx;vec3 x2=x0-i2+C.yyy;vec3 x3=x0-D.yyy;
i=m289(i);vec4 p=perm(perm(perm(i.z+vec4(0.,i1.z,i2.z,1.))+i.y+vec4(0.,i1.y,i2.y,1.))+i.x+vec4(0.,i1.x,i2.x,1.));
float n_=.142857142857;vec3 ns=n_*D.wyz-D.xzx;vec4 j=p-49.*floor(p*ns.z*ns.z);vec4 x_=floor(j*ns.z);vec4 y_=floor(j-7.*x_);
vec4 x=x_*ns.x+ns.yyyy;vec4 y=y_*ns.x+ns.yyyy;vec4 h=1.-abs(x)-abs(y);vec4 b0=vec4(x.xy,y.xy);vec4 b1=vec4(x.zw,y.zw);
vec4 s0=floor(b0)*2.+1.;vec4 s1=floor(b1)*2.+1.;vec4 sh=-step(h,vec4(0.));vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy;vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
vec3 p0=vec3(a0.xy,h.x);vec3 p1=vec3(a0.zw,h.y);vec3 p2=vec3(a1.xy,h.z);vec3 p3=vec3(a1.zw,h.w);
vec4 nr=tis(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3)));p0*=nr.x;p1*=nr.y;p2*=nr.z;p3*=nr.w;
vec4 m=max(.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.);m=m*m;return 42.*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));}


// the prototype's top-view camera distance (fitDist * .92): fog and dot sizes depend on it
float CamDist() { float r = length(uH); return (r * 2.05 + 1.) * .92; }

// scatter: the network drifts apart on noise (kind 3 = box: never)
vec3 Scatter(vec3 p, float lv, float sd, float kind) {
    float amt = kind > 2.5 ? 0. : uScatter * (kind > 1.5 ? 1.25 : (0.55 + 0.25 * lv / 3.));
    if (amt > 0.001) {
        vec3 q = p * 1.3 + vec3(0., 0., uTime * .12) + sd * 3.;
        vec3 dsp = vec3(snoise(q), snoise(q + 17.1), snoise(q + 31.7));
        vec3 q2 = p * 3.5 + vec3(uTime * .2) + sd * 7.;
        dsp += .45 * vec3(snoise(q2), snoise(q2 + 5.2), snoise(q2 + 9.4));
        p += dsp * amt * .55;
    }
    return p;
}

// view depth from the camera (for fog and point sizes)
float ViewDepth(vec3 p) { return -(uTDMats[TDCameraIndex()].cam * vec4(p, 1.)).z; }

// colour + alpha of one vertex, as the prototype. age = grow - birth (birth units).
// Depth (25 Nov, "it does not look like a volume"): the fog runs over the container's own
// thickness (the prototype's range, made for its orbit view, hardly changes from the top),
// and with Depth Blur each vertex is split between a sharp near layer and a blurred deep one.
void Shade(float age, float lv, float kind, float dim, vec3 p, out vec3 col, out float a, out float vis, out float dz) {
    dz = ViewDepth(p);
    vis = kind > 1.5 ? 1. : smoothstep(-.02, .06, age);
    float tip = kind > 2.5 ? 0. : exp(-max(age, 0.) * 3.) * 1.2;
    float lb = lv < .5 ? .75 : lv < 1.5 ? .55 : lv < 2.2 ? .34 : lv < 2.7 ? .5 : .3;
    if (kind > 0.5 && kind < 1.5) lb = 1.;
    float d = uCam.x;
    float fogk = mix(1., .08, smoothstep(d - uH.y, d + uH.y, dz) * uLook.y);
    col = vec3(1.) * (lb + tip);
    a = vis * fogk * uLook.x * dim;
    if (kind < 1.5) a *= 1. - uScatter * .6;
    float near = smoothstep(-uH.y, uH.y, p.y);           // 1 at the top of the volume
    if (uSlice.x > .5) a *= uSlice.x < 1.5 ? near : 1. - near;
}

// 3 Dec (Halim: feet visuals like the main canvas): lines as quads of uLineW px between their two
// ends, like render_v9's mat_v9_lines (a GL line is always 1 px). The geometry is a 1 x 1
// Rectangle SOP: corner x > 0 = end B, corner y = +-0.5 across. uLineW <= 0 = old 1 px lines
// are not possible any more on a Rectangle, so the quad is at least 1 px wide.
uniform float uLineW;
vec4 LineQuad(vec3 pa, vec3 pb, out bool endB) {
    vec3 corner = TDPos();
    endB = corner.x > 0.;
    vec4 ca = TDWorldToProj(vec4(pa, 1.)), cb = TDWorldToProj(vec4(pb, 1.));
    vec2 sa = ca.xy / ca.w * uRes * .5, sb = cb.xy / cb.w * uRes * .5;
    vec2 dir = sb - sa;
    dir = length(dir) > 1e-4 ? normalize(dir) : vec2(1., 0.);
    vec2 side = vec2(-dir.y, dir.x) * corner.y * max(uLineW, 1.);
    vec4 cp = endB ? cb : ca;
    cp.xy += side / (uRes * .5) * cp.w;
    return cp;
}

// idle web lifetime (25 Nov, Halim: fade, don't shrink): 1 while young, 0 once a part is
// older than lifetime + fade length; the fade sweeps through the web in the order it grew
float Alive(float age) { return 1. - smoothstep(uLife.x, uLife.x + uLife.y, age); }

// dot size in pixels (prototype gl_PointSize; same size at the mid plane whatever the camera
// distance, bigger above it with perspective)
float DotSize(float lv, float kind, float dz, float vis) {
    return clamp(uRes.y * (kind > 1.5 ? .016 : .04 * lv) / CamDist() * uCam.x / max(dz, .1), 1., 24.) * vis;
}
#endif
