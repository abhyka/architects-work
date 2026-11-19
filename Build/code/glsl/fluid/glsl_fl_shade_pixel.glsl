// glsl_fl_shade_pixel.glsl  -  fluid / glsl_fl_shade (glslmultiTOP)
//
// Makes the dye look like a glossy liquid, in the brief's palette (black, deep blue, white):
//   - dye amount is treated as the HEIGHT of a surface; its slope gives a surface normal
//   - body = deep blue, darker where thin, a bit lighter where branch-dye (wakes) mixes in
//   - white specular highlights where the surface catches the light (the glossy folds)
//   - a faint blue rim on steep slopes, so edges of folds glow
//
// Input 0 = null_dye (R body dye, G branch dye)
// Uniforms: uBase (Colors page, deep blue), uRelief (surface steepness), uGloss (highlight strength)

uniform vec4  uBase;
uniform float uRelief;
uniform float uGloss;

out vec4 fragColor;

float H(vec2 uv)
{
    vec2 d = texture(sTD2DInputs[0], uv).rg;
    return 1.0 - exp(-1.5 * (d.r + d.g));          // soft 0..1 "thickness"
}

void main()
{
    vec2  uv = vUV.st;
    vec2  t  = uTD2DInfos[0].res.xy;
    vec2  dye = texture(sTD2DInputs[0], uv).rg;
    float h  = H(uv);

    // surface normal from the slope of the dye
    float gx = H(uv + vec2(t.x, 0.0)) - H(uv - vec2(t.x, 0.0));
    float gy = H(uv + vec2(0.0, t.y)) - H(uv - vec2(0.0, t.y));
    vec3  n  = normalize(vec3(-gx * uRelief, -gy * uRelief, 1.0));

    vec3  L    = normalize(vec3(-0.45, 0.55, 0.70));
    vec3  V    = vec3(0.0, 0.0, 1.0);
    float diff = max(dot(n, L), 0.0);
    float spec = pow(max(dot(n, normalize(L + V)), 0.0), 60.0);
    float rim  = pow(1.0 - n.z, 2.0);

    float wake = dye.g / (dye.r + dye.g + 1e-4);    // 0 body .. 1 branch dye
    vec3  body = mix(uBase.rgb, uBase.rgb * 2.2 + vec3(0.05), 0.5 * wake);

    vec3 col = body * h * (0.35 + 0.65 * diff)
             + vec3(1.0) * spec * uGloss * h
             + uBase.rgb * 2.0 * rim * h;

    fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
