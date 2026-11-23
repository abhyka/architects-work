// glsl_testview_pixel.glsl - /output/glsl_testview (GLSL Multi TOP)
// One combined test view: every surface drawn to scale where it sits on the floor,
// the corridor LED strip along the bottom. Rects are in pixels, top-left origin
// (x, y, w, h); a rect with w = 0 is not drawn. Layout maths lives in OutputExt.
// input 0: main canvas (loop + network)   input 1: tracked area (feet)   input 2: LED strip preview
uniform vec4 uMain;
uniform vec4 uTracked;
uniform vec4 uStrip;
uniform vec4 uStyle;     // x = background grey, y = outline grey, z = outline px

out vec4 fragColor;

// colour of one rect at pixel p (top-left origin), or -1 alpha when p is outside it
vec4 drawRect(vec4 r, vec2 p, int src)
{
	if (r.z <= 0.0 || p.x < r.x || p.y < r.y || p.x >= r.x + r.z || p.y >= r.y + r.w)
		return vec4(-1.0);
	vec2 uv = vec2((p.x - r.x) / r.z, 1.0 - (p.y - r.y) / r.w);   // image top = rect top
	float edge = min(min(p.x - r.x, r.x + r.z - p.x), min(p.y - r.y, r.y + r.w - p.y));
	if (edge < uStyle.z)
		return vec4(vec3(uStyle.y), 1.0);
	vec4 c;
	if (src == 0) c = texture(sTD2DInputs[0], uv);
	else if (src == 1) c = texture(sTD2DInputs[1], uv);
	else c = texture(sTD2DInputs[2], uv);
	return vec4(c.rgb, 1.0);
}

void main()
{
	vec2 p = vec2(gl_FragCoord.x, uTDOutputInfo.res.w - gl_FragCoord.y);
	vec4 c = vec4(vec3(uStyle.x), 1.0);
	vec4 m = drawRect(uMain, p, 0);     if (m.a >= 0.0) c = m;
	vec4 t = drawRect(uTracked, p, 1);  if (t.a >= 0.0) c = t;
	vec4 s = drawRect(uStrip, p, 2);    if (s.a >= 0.0) c = s;
	fragColor = TDOutputSwizzle(c);
}
