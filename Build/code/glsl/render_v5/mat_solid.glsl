// mat_solid.glsl - render_v5 (Halim, 26 Nov: references = Refik Anadol's dense, opaque, lit
// particle sculptures; "mycelium as the sculpture", step 1 = opaque + lit). Draws the v4 free
// particles (same simulation: render_v4 glsl_free_update) as small SOLID spheres: every point
// sprite is shaded like a ball (normal from the sprite coordinate), lit by a key light from
// above plus a soft fill, opaque and depth tested, so front particles hide the ones behind and
// the masses read as a physical material. Size is in metres (shrinks with distance like a real
// object). Particles away from the living network shrink (the v4 visibility g: aura / fade
// in-out), so the solid mass gathers around the mycelium.
uniform sampler2D sState, sLook;   // render_v4: state (x y z life), look (r = on a current, g = visibility)
uniform vec3 uH;
uniform vec4 uSolid;      // x = element size (m), y = px per metre at distance 1, z = min visibility drawn, w = light height
uniform vec4 uShade;      // x = ambient, y = key, z = depth darkening (0..1), w = current brightness boost
uniform vec4 uCam;        // x = camera distance to the volume centre
#ifdef TD_VERTEX_SHADER
out V { float lit; float bright; } oV;
void main() {
    int id = TDInstanceID();
    ivec2 ts = textureSize(sState, 0);
    ivec2 c = ivec2(id % ts.x, id / ts.x);
    vec4 P = texelFetch(sState, c, 0);
    vec2 look = texelFetch(sLook, c, 0).rg;
    float vis = look.g * smoothstep(0., 1., P.w);
    vec4 view = uTDMats[TDCameraIndex()].cam * vec4(P.xyz, 1.);
    float dz = max(-view.z, .05);
    float deep = smoothstep(uCam.x - uH.y, uCam.x + uH.y, dz);   // 0 top, 1 bottom of the volume
    float s = uSolid.x * smoothstep(uSolid.z, 1., vis);          // away from the network: smaller
    oV.lit = 1. - uShade.z * deep;
    oV.bright = 1. + uShade.w * look.r;
    gl_Position = TDWorldToProj(vec4(P.xyz, 1.));
    gl_PointSize = s * uSolid.y / dz;
    if (gl_PointSize < .7) gl_Position = vec4(2., 2., 2., 1.);   // too small: not drawn
}
#endif
#ifdef TD_PIXEL_SHADER
in V { float lit; float bright; } iV;
layout(location = 0) out vec4 oColor;
void main() {
    TDCheckDiscard();
    vec2 q = gl_PointCoord * 2. - 1.;
    float rr = dot(q, q);
    if (rr > 1.) discard;                                        // round
    vec3 n = vec3(q.x, -q.y, sqrt(1. - rr));                     // sphere normal (view space)
    vec3 L = normalize(vec3(-.35, .45, uSolid.w));               // key light: above, a little from the side
    float diff = max(dot(n, L), 0.);
    float rim = pow(1. - n.z, 3.) * .15;
    float v = (uShade.x + uShade.y * diff + rim) * iV.lit * iV.bright;
    oColor = TDOutputSwizzle(vec4(vec3(v), 1.));
}
#endif
