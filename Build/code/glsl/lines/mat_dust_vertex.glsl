// mat_dust_vertex.glsl - /lines/mat_dust* (GLSL MAT, vertex shader)
// DUST look: every instance of a tiny square is one particle; its position and age come
// from the particle state texture (glsl_dust_sim), read by instance number. Fades in over
// the first 15 % of its life and out over the last 40 %.
uniform sampler2D sState;
uniform vec4 uDraw;     // size (m), brightness, life (s), 0

out Vert { float a; } oVert;

void main()
{
	int id = TDInstanceID();
	ivec2 sz = textureSize(sState, 0);
	vec4 st = texelFetch(sState, ivec2(id % sz.x, id / sz.x), 0);
	float life = uDraw.z;
	float t = st.z / life;
	float a = (st.z < 0.0 || st.z > life) ? 0.0
	        : smoothstep(0.0, 0.15, t) * (1.0 - smoothstep(0.6, 1.0, t));
	vec3 pos = TDPos() * uDraw.x;
	pos.xy += (a > 0.0) ? st.xy : vec2(-1000.0);
	oVert.a = a * uDraw.y;
	gl_Position = TDWorldToProj(TDDeform(pos));
}
