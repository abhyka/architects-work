// mat_solid.glsl - render_v5 (Halim, 26 Nov: references = Refik Anadol's dense, opaque, lit
// particle sculptures; "mycelium as the sculpture"). Draws the v4 free particles (same
// simulation: render_v4 glsl_free_update; step 2 gathers them into tubes along the branches)
// as small SOLID elements: opaque and depth tested, so front elements hide the ones behind and
// the masses read as a physical material; lit by a key light from above plus a rim. Size is in
// metres (shrinks with distance like a real object). Particles away from the living network
// shrink (the v4 visibility g: aura / fade in-out).
// Step 3 (26 Nov): every particle has its own size (Size Variation: most small, a few large)
// and the element is a sphere or a SLAB, a flat bevelled tile seen from above (like a chip or
// a block), turned with the particle's direction of motion (look b), so the slabs follow the flow.
uniform sampler2D sState, sLook;   // render_v4: state (x y z life), look (r on a current, g visibility, b direction)
uniform vec3 uH;
uniform vec4 uSolid;      // x = element size (m), y = px per metre at distance 1, z = min visibility drawn, w = light height
uniform vec4 uShade;      // x = ambient, y = key, z = depth darkening (0..1), w = current brightness boost
uniform vec4 uCam;        // x = camera distance to the volume centre
uniform vec4 uForm;       // x = shape (0 sphere, 1 slab), y = size variation (0..1), z = slab width (0..1), w = bevel
uniform vec4 uTilt;       // x = random tilt of every element (0 = all face up): each catches the light differently
uniform vec4 uFill;       // x = brightness of the fill away from the network (0..1), y = v4 Calm Far (the fill's visibility)
float Hash(uint n) { n = (n ^ 61u) ^ (n >> 16u); n *= 9u; n ^= n >> 4u; n *= 0x27d4eb2du; n ^= n >> 15u; return float(n) / 4294967295.; }
#ifdef TD_VERTEX_SHADER
out V { float lit; float bright; float ang; vec2 tilt; float dz; float rad; } oV;
void main() {
    int id = TDInstanceID();
    ivec2 ts = textureSize(sState, 0);
    ivec2 c = ivec2(id % ts.x, id / ts.x);
    vec4 P = texelFetch(sState, c, 0);
    vec3 look = texelFetch(sLook, c, 0).rgb;
    float vis = look.g * smoothstep(0., 1., P.w);
    vec4 view = uTDMats[TDCameraIndex()].cam * vec4(P.xyz, 1.);
    float dz = max(-view.z, .05);
    float deep = smoothstep(uCam.x - uH.y, uCam.x + uH.y, dz);   // 0 top, 1 bottom of the volume
    float h = Hash(uint(id));
    float vary = mix(1., .45 + 2.2 * h * h * h, uForm.y);        // most small, a few large
    float s = uSolid.x * vary * smoothstep(uSolid.z, 1., vis);   // away from the network: smaller
    oV.lit = 1. - uShade.z * deep;
    // fill vs tubes (26 Nov: darker fill so the mycelium stands out): visibility runs from Calm
    // Far (far from the network) to 1 (in and near the tubes)
    float core = smoothstep(uFill.y, 1., vis);
    oV.bright = (1. + uShade.w * look.r) * mix(uFill.x, 1., core);
    oV.ang = look.b;
    oV.dz = dz;
    oV.rad = .5 * s;
    oV.tilt = (vec2(Hash(uint(id) * 7u + 3u), Hash(uint(id) * 13u + 11u)) * 2. - 1.) * uTilt.x;
    gl_Position = TDWorldToProj(vec4(P.xyz, 1.));
    gl_PointSize = s * uSolid.y / dz;
    if (gl_PointSize < .7) gl_Position = vec4(2., 2., 2., 1.);   // too small: not drawn
}
#endif
#ifdef TD_PIXEL_SHADER
in V { float lit; float bright; float ang; vec2 tilt; float dz; float rad; } iV;
layout(location = 0) out vec4 oColor;
layout(location = 1) out vec4 oData;   // surface mode (26 Nov): r = depth of the element's surface (m), g = its brightness
void main() {
    TDCheckDiscard();
    vec2 q = gl_PointCoord * 2. - 1.;                            // y down = +z from above
    vec3 n;
    if (uForm.x < .5) {                                          // sphere
        float rr = dot(q, q);
        if (rr > 1.) discard;
        n = vec3(q.x, -q.y, sqrt(1. - rr));
    } else {                                                     // slab, along the motion
        vec2 d = vec2(cos(iV.ang), sin(iV.ang));
        vec2 e = vec2(dot(q, d), dot(q, vec2(-d.y, d.x)));       // along, across
        vec2 half_ = vec2(.92, .92 * clamp(uForm.z, .05, 1.));
        vec2 a = abs(e) / half_;
        if (max(a.x, a.y) > 1.) discard;
        // bevel: near an edge the surface tilts outward, so every tile catches the light
        vec2 b = smoothstep(1. - uForm.w, 1., a) * sign(e);
        vec2 tilt = b.x * d + b.y * vec2(-d.y, d.x);             // back to sprite space
        n = normalize(vec3(tilt.x, -tilt.y, 1.2));
    }
    n = normalize(n + vec3(iV.tilt, 0.));                       // every element sits at its own angle
    vec3 L = normalize(vec3(-.35, .45, uSolid.w));               // key light: above, a little from the side
    float diff = max(dot(n, L), 0.);
    float rim = pow(1. - n.z, 3.) * .15;
    float v = (uShade.x + uShade.y * diff + rim) * iV.lit * iV.bright;
    oColor = TDOutputSwizzle(vec4(vec3(v), 1.));
    // depth of this point of the element (a sphere bulges toward the camera) for the smooth surface
    oData = TDOutputSwizzle(vec4(iV.dz - n.z * iV.rad, iV.lit * iV.bright, 0., 1.));
}
#endif
