// glsl_field_pixel.glsl  -  growth / glsl_field (glslmultiTOP, pixel shader)
//
// Turns the grown skeleton into a FLOW FIELD that covers the whole canvas.
// Every segment pushes the flow in its own direction (root -> tip). Each pixel blends
// the pushes of all segments, weighted by how close they are and how thick they are.
// So the branches don't mask anything: they bend the flow everywhere around them,
// strongest near the branches and fading with distance.
//
// Output (32-bit float RGBA):
//   R, G = flow vector. Direction = blended branch direction. Length 0..1:
//          ~1 on and right next to branches, smaller far away or where branches disagree.
//   B, A = vector from this pixel to the closest point on any branch, in metres
//          (lets the particles gather gently toward branches).
//
// Input 0 = null_segments: a (max segments) x 2 float texture written by GrowthExt
//   row 0: x0, y0, x1, y1      row 1: s0, s1, -, -   (s0 < 0 marks the end of the list)
//
// Uniforms (Vectors page):
//   uCanvas  = canvas size in metres, e.g. 7 3
//   uReach   = how far a branch's push reaches, metres (~0.35)
//
// Cost grows with pixels x segments, so this runs at a low resolution and only cooks
// when the network changed.

uniform vec2  uCanvas;
uniform float uReach;

#define MAX_SEGMENTS 4096

out vec4 fragColor;

void main()
{
    vec2  p      = vUV.st * uCanvas;
    float reach  = max(uReach, 1e-3);

    vec2  flow   = vec2(0.0);
    float wsum   = 0.0;
    float best   = 1e9;
    vec2  toNear = vec2(0.0);

    for (int i = 0; i < MAX_SEGMENTS; i++)
    {
        vec4 w = texelFetch(sTD2DInputs[0], ivec2(i, 1), 0);
        if (w.x < 0.0)
            break;
        vec4  s  = texelFetch(sTD2DInputs[0], ivec2(i, 0), 0);
        vec2  a  = s.xy;
        vec2  ab = s.zw - s.xy;
        float L2 = dot(ab, ab);
        if (L2 < 1e-10)
            continue;
        float h = clamp(dot(p - a, ab) / L2, 0.0, 1.0);
        vec2  q = a + ab * h;
        float d = distance(p, q);

        if (d < best)
        {
            best   = d;
            toNear = q - p;
        }

        // thin tips still steer a little; trunks steer most. Weight by segment length
        // so the result doesn't depend on how finely a branch is cut up.
        float thick = 0.3 + 0.7 * mix(w.x, w.y, h);
        float k     = thick * exp(-d / reach) * sqrt(L2);
        flow += ab * inversesqrt(L2) * k;
        wsum += k;
    }

    // Normalise by the total weight plus a small floor: near branches the length is ~1,
    // far from everything (wsum small) it fades toward 0 instead of jumping around.
    float floorW = 0.02 * reach;
    vec2  v      = flow / (wsum + floorW);

    if (best > 1e8)
        toNear = vec2(0.0);

    fragColor = TDOutputSwizzle(vec4(v, toNear));
}
