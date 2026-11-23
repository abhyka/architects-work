// glsl_feet_pixel.glsl  -  feet / glsl_feet (glslmultiTOP, pixel shader)
//
// F2 projection at feet (stub look): one visual per tracked person, drawn in floor metres
// so it is resolution-independent.
//   - a RING around where they stand
//   - a small POINTER just outside the ring, in the direction they're heading
// Each person is multiplied by their fade (fades in on spawn, out after they're lost).
// Transparent background: rgb premultiplied by alpha.
//
// Image orientation: the image covers the tracked-area surface (uSurface = x, y, w, h in
// metres). Left = x, right = x + w; TOP of the image = y (the main-canvas side), bottom =
// y + h (the corridor side) - same as the tracking preview.
//
// Input 0 = null_feetdata (MAX x 2 float): row 0 x, y, hx, hy; row 1 fade, age, id, -
//           (fade < 0 ends the list)
// Uniforms: uSurface (vec4 x, y, w, h), uRadius (m), uRing (ring width, m),
//           uPointer (0 / 1), uColor (Colors page, rgb)

uniform vec4  uSurface;
uniform float uRadius;
uniform float uRing;
uniform float uPointer;
uniform vec4  uColor;

#define MAX_PEOPLE 64

out vec4 fragColor;

void main()
{
    vec2  uv  = vUV.st;
    vec2  p   = vec2(uSurface.x + uv.x * uSurface.z, uSurface.y + (1.0 - uv.y) * uSurface.w);
    float px  = uSurface.z / uTDOutputInfo.res.z;          // metres per pixel (for soft edges)
    float a   = 0.0;

    for (int i = 0; i < MAX_PEOPLE; i++)
    {
        vec4 m = texelFetch(sTD2DInputs[0], ivec2(i, 1), 0);
        if (m.x < 0.0)
            break;
        vec4 s = texelFetch(sTD2DInputs[0], ivec2(i, 0), 0);
        vec2 d = p - s.xy;
        float r = length(d);

        // ring
        float ring = 1.0 - smoothstep(0.5 * uRing - px, 0.5 * uRing + px, abs(r - uRadius));

        // pointer: a short wedge just outside the ring, facing the heading
        float ptr = 0.0;
        if (uPointer > 0.5)
        {
            vec2  h     = normalize(s.zw + vec2(1e-6));
            float along = dot(d, h);
            float side  = abs(dot(d, vec2(-h.y, h.x)));
            float t     = (along - uRadius * 1.1) / (uRadius * 0.45);      // 0 at base .. 1 at tip
            float width = (1.0 - t) * uRadius * 0.28;
            ptr = (t > 0.0 && t < 1.0) ? 1.0 - smoothstep(width - px, width + px, side) : 0.0;
        }

        a = max(a, max(ring, ptr) * clamp(m.x, 0.0, 1.0));
    }

    fragColor = TDOutputSwizzle(vec4(uColor.rgb * a, a));
}
