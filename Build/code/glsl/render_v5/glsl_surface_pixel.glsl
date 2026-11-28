// glsl_surface_pixel.glsl - render_v5 surface mode: lights the smoothed depth image as one
// continuous surface. View-space position from depth + pixel (perspective), normal from the
// smaller of the left / right (and up / down) differences so silhouettes stay crisp, then the
// same key light + rim as the beads, a soft specular, times the smoothed brightness (fill /
// tubes / depth darkening). Input 0: smoothed data (r depth, 0 = background; g brightness).
uniform vec4 uView;    // x = tan(half field of view), y = light height
uniform vec4 uLight;   // x = ambient, y = key, z = specular, w = rim
layout(location = 0) out vec4 fragColor;
vec3 Pos(vec2 uv, float d) { return vec3((uv * 2. - 1.) * uView.x * d, -d); }
void main() {
    vec2 px = 1. / vec2(textureSize(sTD2DInputs[0], 0));
    vec2 uv = vUV.st;
    vec4 c = texture(sTD2DInputs[0], uv);
    if (c.r < .01) { fragColor = TDOutputSwizzle(vec4(0., 0., 0., 1.)); return; }
    vec3 P = Pos(uv, c.r);
    vec4 l = texture(sTD2DInputs[0], uv - vec2(px.x, 0.)), r = texture(sTD2DInputs[0], uv + vec2(px.x, 0.));
    vec4 b = texture(sTD2DInputs[0], uv - vec2(0., px.y)), t = texture(sTD2DInputs[0], uv + vec2(0., px.y));
    vec3 dxp = r.r > .01 ? Pos(uv + vec2(px.x, 0.), r.r) - P : vec3(1e3);
    vec3 dxm = l.r > .01 ? P - Pos(uv - vec2(px.x, 0.), l.r) : vec3(1e3);
    vec3 dyp = t.r > .01 ? Pos(uv + vec2(0., px.y), t.r) - P : vec3(1e3);
    vec3 dym = b.r > .01 ? P - Pos(uv - vec2(0., px.y), b.r) : vec3(1e3);
    vec3 dx = abs(dxp.z) < abs(dxm.z) ? dxp : dxm;
    vec3 dy = abs(dyp.z) < abs(dym.z) ? dyp : dym;
    vec3 n = normalize(cross(dx, dy));
    if (n.z < 0.) n = -n;
    vec3 L = normalize(vec3(-.35, .45, uView.y));
    float diff = max(dot(n, L), 0.);
    vec3 H = normalize(L + vec3(0., 0., 1.));
    float spec = pow(max(dot(n, H), 0.), 40.) * uLight.z;
    float rim = pow(1. - max(n.z, 0.), 3.) * uLight.w;
    float v = (uLight.x + uLight.y * diff + rim) * c.g + spec * c.g;
    fragColor = TDOutputSwizzle(vec4(vec3(v), 1.));
}
