// glsl_dust_sim_pixel.glsl - /lines/glsl_dust_sim* (GLSL Multi TOP, feedback loop)
// DUST look: one pixel = one particle. State: x, y (growth metres), age (s), seed.
//   age < 0        waiting to appear (invisible, staggered start)
//   0 .. life      alive: flows along the branch direction, pulled to the filament centre
//   < -100         no branch found to spawn on yet: tries again next frame
// input 0: previous state (feedback)   input 1: flow field (dustfield.py, blurred):
//   r, g = direction x weight, b = weight (branch density)
uniform vec4 uDomain;   // x0, y0, w, h of the field, growth metres
uniform vec4 uSim;      // dt (s), speed (m/s), life (s), pull (m/s toward the filament centre)
uniform vec4 uSim2;     // frame, density threshold, jitter (m/s), 0

#define STATE 0
#define FIELD 1

out vec4 fragColor;

float Hash(vec2 p)
{
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

vec4 Field(vec2 pos)
{
	return texture(sTD2DInputs[FIELD], (pos - uDomain.xy) / uDomain.zw);
}

void main()
{
	ivec2 ij = ivec2(gl_FragCoord.xy);
	vec4 st = texelFetch(sTD2DInputs[STATE], ij, 0);
	vec2 p = st.xy;
	float age = st.z;
	float seed = st.w > 0.0 ? st.w : Hash(vec2(ij) * 1.37) + 0.001;
	float dt = uSim.x, life = uSim.z, thr = uSim2.y;

	bool dead = age < -100.0;
	if (!dead && age < 0.0) {
		age += dt;                                   // waiting: just count down
	} else if (!dead) {
		vec4 f = Field(p);
		bool outside = any(lessThan(p, uDomain.xy)) || any(greaterThan(p, uDomain.xy + uDomain.zw));
		if (age > life || f.z < thr || outside) {
			dead = true;
		} else {
			vec2 dir = f.xy / max(f.z, 1e-4);
			float m = length(dir);
			dir = m > 1e-4 ? dir / m : vec2(0.0);
			vec2 e = uDomain.zw / vec2(textureSize(sTD2DInputs[FIELD], 0));
			vec2 g = vec2(Field(p + vec2(e.x, 0.0)).z - Field(p - vec2(e.x, 0.0)).z,
			              Field(p + vec2(0.0, e.y)).z - Field(p - vec2(0.0, e.y)).z);
			float gl = length(g);
			g = gl > 1e-6 ? g / gl : vec2(0.0);
			vec2 jit = vec2(Hash(vec2(seed * 17.0, uSim2.x)), Hash(vec2(uSim2.x * 0.71, seed * 29.0))) - 0.5;
			p += (dir * uSim.y + g * uSim.w + jit * uSim2.z) * dt;
			age += dt;
		}
	}
	if (dead) {
		// respawn: try random spots, keep the first that lies on a branch
		float s = Hash(vec2(ij) * 0.73 + vec2(uSim2.x * 0.0137, seed));
		bool ok = false;
		vec2 cand = p;
		for (int k = 0; k < 12; k++) {
			vec2 r = vec2(Hash(vec2(s * 91.7 + float(k) * 3.1, float(ij.x) + uSim2.x * 0.013)),
			              Hash(vec2(float(ij.y) + float(k) * 13.1, s * 37.3 + uSim2.x * 0.029)));
			cand = uDomain.xy + r * uDomain.zw;
			if (Field(cand).z > thr * 2.0) { ok = true; break; }
		}
		p = cand;
		age = ok ? -Hash(vec2(s, 7.0)) * 0.3 * life : -1000.0;
		seed = fract(seed + 0.618034) + 0.001;
	}
	fragColor = vec4(p, age, seed);
}
