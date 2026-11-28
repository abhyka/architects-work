// glsl_smooth_pixel.glsl - render_v5 surface mode (26 Nov: "more smooth, they seem disconnected"):
// one pass of a separable BILATERAL blur on the element depth image (render_solid buffer 1:
// r = surface depth in metres, g = brightness, a = covered). Neighbours only count if their depth
// is close (Depth Falloff), so separate layers do not melt into each other; uncovered pixels
// (a = 0, the black background) never count. Run twice: horizontal, then vertical.
uniform vec4 uBlur;   // x = radius (px), y = depth falloff (m), z = direction x, w = direction y
layout(location = 0) out vec4 fragColor;
void main() {
    vec2 px = 1. / vec2(textureSize(sTD2DInputs[0], 0));
    vec4 c = texture(sTD2DInputs[0], vUV.st);
    if (c.r < .01) { fragColor = TDOutputSwizzle(vec4(0.)); return; }
    float r = max(uBlur.x, 1.);
    vec2 dir = uBlur.zw * px * (r / 8.);              // 17 taps across 2 x radius
    vec3 sum = vec3(0.); float wsum = 0.;
    for (int i = -8; i <= 8; i++) {
        vec4 s = texture(sTD2DInputs[0], vUV.st + dir * float(i));
        if (s.r < .01) continue;
        float g = exp(-float(i * i) / 32.);
        float dd = (s.r - c.r) / max(uBlur.y, 1e-4);
        float w = g * exp(-dd * dd);
        sum += vec3(s.r, s.g, 1.) * w; wsum += w;
    }
    fragColor = TDOutputSwizzle(vec4(sum.x / wsum, sum.y / wsum, 0., 1.));
}
