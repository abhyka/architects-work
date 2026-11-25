// v4_common.glsl - shared code for the v4 "growing field" renderer (render_v4): simplex
// noise, hash, the baked attraction field (stacked-slice image, trilinear by hand) and fog.
// Used by the particle update TOPs and the particle MATs. Port of the prototype's v4
// (reference/volumetric-mycelium.html: BUPD / BVS bound particles, PUPD / PVS free ones).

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

uniform vec2 uLife;    // lifetime, fade length (birth units): the idle web fades out with age
float Alive(float age) { return 1. - smoothstep(uLife.x, uLife.x + uLife.y, age); }

float h1(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

// attraction field: (nz, ny, nx) cells baked by bake_bank.field(); the ny horizontal slices
// are tiled in a grid of cols = ceil(sqrt(ny)) columns (GrowthExt._fieldAtlas): cell
// (x, y, z) is texel (tx * nx + x, ty * nz + z), tx = y % cols, ty = y / cols.
// uvw in 0..1 over the container. Trilinear like the prototype's 3D texture.
vec4 FieldFetch(sampler2D f, ivec3 c, ivec3 n) {
    c = clamp(c, ivec3(0), n - 1);
    int cols = int(ceil(sqrt(float(n.y))));
    return texelFetch(f, ivec2((c.y % cols) * n.x + c.x, (c.y / cols) * n.z + c.z), 0);
}
vec4 Field(sampler2D f, vec3 uvw, vec3 N) {
    ivec3 n = ivec3(N + .5);
    vec3 g = clamp(uvw, 0., 1.) * N - .5;
    ivec3 c0 = ivec3(floor(g));
    vec3 t = g - floor(g);
    vec4 r = vec4(0.);
    for (int k = 0; k < 8; k++) {
        ivec3 o = ivec3(k & 1, (k >> 1) & 1, (k >> 2) & 1);
        vec3 w = mix(1. - t, t, vec3(o));
        r += FieldFetch(f, c0 + o, n) * w.x * w.y * w.z;
    }
    return r;
}
