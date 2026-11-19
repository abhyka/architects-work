// glsl_guide_pixel.glsl  -  sketch_flow / glsl_guide (glslmultiTOP, pixel shader)
//
// FAKE GROWTH for the particle look test.
// Three hand-placed main strands (smooth Catmull-Rom curves). Off each main strand grow
// side branches (hyphae), and off each side branch grow a few short hairs. Side branches
// are generated from a hash, so changing uSeed gives a different but stable network.
// Later the real growth system (space colonization) replaces this file;
// the particles don't care where the strands come from.
//
// Output (pixel format MUST be 32-bit float RGBA, otherwise negatives get clipped):
//   R, G = vector from this pixel to the closest point on any strand, in metres
//   B, A = direction the strand runs there (root -> tip), scaled by its STRENGTH:
//          main strands 1.0, side branches ~0.7, hairs ~0.45, fading to 0 at every tip.
//          Particles use the strength to decide how hard that strand holds them,
//          so strands thin out and let go at their tips instead of piling up there.
//
// Uniforms (Vectors page):
//   uCanvas  = canvas size in metres, e.g. 7 3
//   uSeed    = any number, picks a different side-branch layout

uniform vec2  uCanvas;
uniform float uSeed;

out vec4 fragColor;

#define NUM_STRANDS     3
#define PTS_PER_STRAND  6
#define SUBSTEPS        8      // curve smoothness: line pieces per control-point gap

#define BRANCHES        9      // side branches per main strand
#define BRANCH_PTS      7      // points per side branch (wiggly polyline)
#define HAIRS           3      // hairs per side branch
#define HAIR_PTS        4

#define TIP_FADE        0.35   // last 35% of every strand/branch fades out

// Control points in METRES on a 7 x 3 m canvas (origin bottom-left).
const vec2 STRANDS[NUM_STRANDS * PTS_PER_STRAND] = vec2[](
    // A: main runner, left to right
    vec2(0.4, 0.6), vec2(1.5, 1.1), vec2(2.6, 0.9), vec2(3.6, 1.5), vec2(4.8, 1.3), vec2(6.5, 1.9),
    // B: branch rising off A
    vec2(2.6, 0.9), vec2(3.0, 1.7), vec2(2.7, 2.3), vec2(3.3, 2.7), vec2(4.2, 2.5), vec2(4.9, 2.8),
    // C: branch dropping off A
    vec2(3.6, 1.5), vec2(4.2, 0.8), vec2(5.0, 0.5), vec2(5.6, 0.9), vec2(6.2, 0.6), vec2(6.7, 0.3)
);

// ---------- helpers ----------

float Hash(float n) { return fract(sin(n * 12.9898 + uSeed * 78.233) * 43758.5453); }

vec2 Rotate(vec2 v, float a)
{
    float c = cos(a), s = sin(a);
    return vec2(c * v.x - s * v.y, s * v.x + c * v.y);
}

vec2 StrandPoint(int s, int i)
{
    i = clamp(i, 0, PTS_PER_STRAND - 1);
    return STRANDS[s * PTS_PER_STRAND + i];
}

vec2 CatmullRom(vec2 p0, vec2 p1, vec2 p2, vec2 p3, float t)
{
    float t2 = t * t;
    float t3 = t2 * t;
    return 0.5 * ((2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3);
}

// point on main strand s at u = 0 (root) .. 1 (tip)
vec2 MainAt(int s, float u)
{
    float x = clamp(u, 0.0, 1.0) * float(PTS_PER_STRAND - 1);
    int   i = min(int(floor(x)), PTS_PER_STRAND - 2);
    return CatmullRom(StrandPoint(s, i - 1), StrandPoint(s, i), StrandPoint(s, i + 1), StrandPoint(s, i + 2), x - float(i));
}

// 1 along most of a strand, easing to 0 at its tip. u = 0 root .. 1 tip
float TipFade(float u) { return 1.0 - smoothstep(1.0 - TIP_FADE, 1.0, u); }

// ---------- closest-strand search ----------

vec2  gP;                 // this pixel, metres
float gBest = 1e9;
vec2  gTo   = vec2(0.0);
vec2  gDir  = vec2(0.0);

// test one small line piece a->b. uA/uB = position along its strand (0..1), w = strand weight
void TestSeg(vec2 a, vec2 b, float uA, float uB, float w)
{
    vec2  ab = b - a;
    float h  = clamp(dot(gP - a, ab) / max(dot(ab, ab), 1e-8), 0.0, 1.0);
    vec2  q  = a + ab * h;
    float d  = distance(gP, q);
    if (d < gBest)
    {
        gBest = d;
        gTo   = q - gP;
        gDir  = normalize(ab) * w * TipFade(mix(uA, uB, h));
    }
}

void main()
{
    gP = vUV.st * uCanvas;

    for (int s = 0; s < NUM_STRANDS; s++)
    {
        // main strand
        int nSeg = (PTS_PER_STRAND - 1) * SUBSTEPS;
        vec2 a = MainAt(s, 0.0);
        for (int k = 1; k <= nSeg; k++)
        {
            float u = float(k) / float(nSeg);
            vec2  b = MainAt(s, u);
            TestSeg(a, b, float(k - 1) / float(nSeg), u, 1.0);
            a = b;
        }

        // side branches
        for (int br = 0; br < BRANCHES; br++)
        {
            float id   = float(s * 97 + br * 13) + 1.0;
            float u0   = 0.08 + 0.80 * (float(br) + Hash(id)) / float(BRANCHES);
            vec2  base = MainAt(s, u0);
            vec2  dir  = normalize(MainAt(s, u0 + 0.01) - MainAt(s, u0 - 0.01));
            float side = Hash(id + 1.0) < 0.5 ? -1.0 : 1.0;
            vec2  head = Rotate(dir, side * radians(30.0 + 40.0 * Hash(id + 2.0)));
            float len  = (0.45 + 0.9 * Hash(id + 3.0)) * (1.0 - 0.5 * u0);   // shorter near the tip
            float segLen = len / float(BRANCH_PTS - 1);

            vec2 bp[BRANCH_PTS];
            bp[0] = base;
            for (int j = 1; j < BRANCH_PTS; j++)
            {
                head  = Rotate(head, (Hash(id + 10.0 + float(j)) - 0.5) * 0.9);   // wiggle
                bp[j] = bp[j - 1] + head * segLen;
            }
            for (int j = 1; j < BRANCH_PTS; j++)
                TestSeg(bp[j - 1], bp[j], float(j - 1) / float(BRANCH_PTS - 1), float(j) / float(BRANCH_PTS - 1), 0.7);

            // hairs off this side branch
            for (int hr = 0; hr < HAIRS; hr++)
            {
                float hid  = id * 7.0 + float(hr) * 3.0 + 50.0;
                int   j0   = 1 + int(Hash(hid) * float(BRANCH_PTS - 3));
                vec2  hd   = normalize(bp[j0 + 1] - bp[j0]);
                float hs   = Hash(hid + 1.0) < 0.5 ? -1.0 : 1.0;
                hd         = Rotate(hd, hs * radians(35.0 + 45.0 * Hash(hid + 2.0)));
                float hlen = 0.12 + 0.30 * Hash(hid + 3.0);
                float hstp = hlen / float(HAIR_PTS - 1);
                vec2  ha   = bp[j0];
                for (int j = 1; j < HAIR_PTS; j++)
                {
                    hd = Rotate(hd, (Hash(hid + 20.0 + float(j)) - 0.5) * 1.1);
                    vec2 hb = ha + hd * hstp;
                    TestSeg(ha, hb, float(j - 1) / float(HAIR_PTS - 1), float(j) / float(HAIR_PTS - 1), 0.45);
                    ha = hb;
                }
            }
        }
    }

    fragColor = TDOutputSwizzle(vec4(gTo, gDir));
}
