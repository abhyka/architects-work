// glsl_network_pixel.glsl  -  network / glsl_network (glslmultiTOP, pixel shader)
//
// F4 networking, STUB visual: shows the connection logic, not the final look (that will
// be the growth system). Drawn in floor metres on the main-canvas surface:
//   - each KEYSTONE: a ring; filled while touched
//   - each CONNECTION: a line growing out of its stone(s)
//       pair  : grows from BOTH stones, meeting in the middle at strength 1
//       reach : grows from stone a toward b only, length = strength x distance
// Transparent background, premultiplied.
//
// Image orientation: uSurface = x, y, w, h (metres). Left = x, TOP = y (the back wall),
// bottom = y + h - same as the tracking preview and the feet layer.
//
// Input 0 = null_netdata (MAX x 3 float):
//   row 0: per connection ax, ay, bx, by
//   row 1: per keystone   x, y, touched, valid   (valid < 0 ends)
//   row 2: per connection strength, kind (1 pair / 0 reach)   (strength < 0 ends)
// Input 1 = the growth (op.Lines null_out_lines, opaque white lines on black, same surface).
// Uniforms: uSurface (vec4), uWidth (line width, m), uStone (keystone ring radius, m),
//           uColor (Colors page), uMode.x = 1: Visual = growth -> draw the growth (its
//           brightness becomes alpha) instead of the stub lines; keystone rings stay.

uniform vec4  uSurface;
uniform float uWidth;
uniform float uStone;
uniform vec4  uColor;
uniform vec4  uMode;

#define MAX_CONN 128
#define MAX_KEYS 32

out vec4 fragColor;

float SegCover(vec2 p, vec2 a, vec2 b, float halfw, float px)
{
    vec2  ab = b - a;
    float h  = clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-10), 0.0, 1.0);
    float d  = distance(p, a + ab * h);
    return 1.0 - smoothstep(halfw - px, halfw + px, d);
}

void main()
{
    vec2  uv = vUV.st;
    vec2  p  = vec2(uSurface.x + uv.x * uSurface.z, uSurface.y + (1.0 - uv.y) * uSurface.w);
    float px = uSurface.z / uTDOutputInfo.res.z;
    float a  = 0.0;

    // connections (stub lines; Visual = growth draws the real growth below instead)
    for (int i = 0; i < MAX_CONN && uMode.x < 0.5; i++)
    {
        vec4 m = texelFetch(sTD2DInputs[0], ivec2(i, 2), 0);
        if (m.x < 0.0)
            break;
        if (m.x <= 0.0)
            continue;
        vec4 s  = texelFetch(sTD2DInputs[0], ivec2(i, 0), 0);
        vec2 A  = s.xy, B = s.zw;
        vec2 AB = B - A;
        if (m.y > 0.5)          // pair: from both ends, meeting in the middle
        {
            a = max(a, SegCover(p, A, A + AB * 0.5 * m.x, 0.5 * uWidth, px));
            a = max(a, SegCover(p, B, B - AB * 0.5 * m.x, 0.5 * uWidth, px));
        }
        else                    // reach: from a toward b
        {
            a = max(a, 0.8 * SegCover(p, A, A + AB * m.x, 0.5 * uWidth, px));
        }
    }

    // keystones
    for (int i = 0; i < MAX_KEYS; i++)
    {
        vec4 k = texelFetch(sTD2DInputs[0], ivec2(i, 1), 0);
        if (k.w < 0.0)
            break;
        float r    = distance(p, k.xy);
        float ring = 1.0 - smoothstep(0.02 - px, 0.02 + px, abs(r - uStone));
        float fill = k.z > 0.5 ? (1.0 - smoothstep(uStone - px, uStone + px, r)) : 0.0;
        a = max(a, max(ring * 0.6, fill));
    }

    vec3 col = uColor.rgb * a;
    if (uMode.x > 0.5)
    {
        vec3  g  = clamp(texture(sTD2DInputs[1], uv).rgb, 0.0, 1.0);   // white lines on black
        float ga = max(g.r, max(g.g, g.b));
        col = max(col, g);
        a   = max(a, ga);
    }
    fragColor = TDOutputSwizzle(vec4(col, a));
}
