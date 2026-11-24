// mat_dust_pixel.glsl - /lines/mat_dust* (GLSL MAT, pixel shader): additive white specks.
in Vert { float a; } iVert;
layout(location = 0) out vec4 oFragColor[TD_NUM_COLOR_BUFFERS];

void main()
{
	TDCheckDiscard();
	oFragColor[0] = TDOutputSwizzle(vec4(vec3(iVert.a), iVert.a));
}
