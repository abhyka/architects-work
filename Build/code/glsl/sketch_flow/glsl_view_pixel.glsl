// glsl_view_pixel.glsl  -  sketch_flow / glsl_view (glslmultiTOP, pixel shader)
//
// Final output switch + a visualisation of the flow field, so you can see what the
// growth network is telling the particles to do.
//
//   uMode 0  PARTICLES  the normal look (input 0, unchanged)
//   uMode 1  FIELD      the field only:
//                         - faint grey backdrop = how strong the flow is there
//                         - short grey lines on a grid = flow direction (dot = head),
//                           longer and brighter where the flow is stronger
//                         - white lines = the branches themselves
//   uMode 2  OVERLAY    the field drawn on top of the particles
//   uMode 3  RD         the reaction-diffusion pattern (input 2, unchanged)
//   uMode 4  RD + FIELD the field drawn on top of the reaction-diffusion (check stripe direction)
//   uMode 5  BRANCHES   the network drawn as lines (input 3, unchanged)
//   uMode 6  BRANCHES + FIELD  the field drawn on top of the lines
//   uMode 7  FLUID + BRANCHES  the glowing lines added on top of the fluid background
//   uMode 8  FLUID      the fluid background only (input 4)
//
// Inputs:   0 = glsl_look (particles)       1 = null_guide (field: RG flow, BA to nearest branch)
//           2 = reaction-diffusion output (rd/null_out_rd)
//           3 = branch lines (lines/null_out_lines)
//           4 = fluid background (fluid/null_out_fluid)
// Uniforms (Vectors page):
//   uMode    0 / 1 / 2 (from sketch_flow's View menu)
//   uCanvas  canvas size in metres, e.g. 7 3
//   uGrid    spacing of the direction lines, metres (~0.15)

uniform float uMode;
uniform vec2  uCanvas;
uniform float uGrid;

#define IN_LOOK  0
#define IN_FIELD 1
#define IN_RD    2
#define IN_LINES 3
#define IN_FLUID 4

out vec4 fragColor;

float SegDist(vec2 p, vec2 a, vec2 b)
{
    vec2  ab = b - a;
    float h  = clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-10), 0.0, 1.0);
    return distance(p, a + ab * h);
}

void main()
{
    int  mode = int(uMode + 0.5);
    if (mode >= 7)
    {
        vec3 fluid = texture(sTD2DInputs[IN_FLUID], vUV.st).rgb;
        vec3 lines = (mode == 7) ? texture(sTD2DInputs[IN_LINES], vUV.st).rgb : vec3(0.0);
        fragColor = TDOutputSwizzle(vec4(min(fluid + lines, vec3(1.0)), 1.0));
        return;
    }
    vec3 look = (mode >= 5) ? texture(sTD2DInputs[IN_LINES], vUV.st).rgb
              : (mode >= 3) ? texture(sTD2DInputs[IN_RD], vUV.st).rgb
                            : texture(sTD2DInputs[IN_LOOK], vUV.st).rgb;
    if (mode == 0 || mode == 3 || mode == 5)
    {
        fragColor = TDOutputSwizzle(vec4(look, 1.0));
        return;
    }

    vec2  p    = vUV.st * uCanvas;
    float px   = uCanvas.x / uTDOutputInfo.res.z;      // metres per output pixel
    float grid = max(uGrid, 4.0 * px);

    vec4  f    = texture(sTD2DInputs[IN_FIELD], vUV.st);
    float mag  = length(f.xy);
    float viz  = 0.10 * clamp(mag, 0.0, 1.0);          // faint strength backdrop

    // direction lines: check this grid cell and its neighbours (lines can stick out)
    vec2 cell = floor(p / grid);
    for (int j = -1; j <= 1; j++)
    for (int i = -1; i <= 1; i++)
    {
        vec2  c  = (cell + vec2(i, j) + 0.5) * grid;
        vec2  v  = texture(sTD2DInputs[IN_FIELD], c / uCanvas).xy;
        float m  = clamp(length(v), 0.0, 1.0);
        if (m < 0.02)
            continue;
        vec2  dir  = v / length(v);
        float halfLen = grid * (0.15 + 0.3 * m);
        vec2  a    = c - dir * halfLen;
        vec2  b    = c + dir * halfLen;
        float line = 1.0 - smoothstep(0.4 * px, 1.2 * px, SegDist(p, a, b));
        float head = 1.0 - smoothstep(1.2 * px, 2.2 * px, distance(p, b));
        viz = max(viz, max(line, head) * (0.25 + 0.4 * m));
    }

    // the branches: where the vector to the nearest branch is (almost) zero
    float d    = length(f.zw);
    float skel = 1.0 - smoothstep(0.6 * px, 1.8 * px, d);
    viz = max(viz, skel);

    vec3 col = (mode == 1) ? vec3(viz) : min(look + vec3(viz) * 0.8, vec3(1.0));
    fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
