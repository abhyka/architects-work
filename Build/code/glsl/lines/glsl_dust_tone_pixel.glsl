// glsl_dust_tone_pixel.glsl - /lines/glsl_dust_tone (GLSL Multi TOP)
// DUST look: soft tone curve for the accumulated specks + trails. Dense spots approach
// white smoothly (1 - e^-x) instead of clipping, faint dust stays faint.
// input 0: the layer(s) of dust, added together (HDR, can be far above 1)
uniform vec4 uTone;   // gain, 0, 0, 0
out vec4 fragColor;

void main()
{
	vec3 c = texture(sTD2DInputs[0], vUV.st).rgb * uTone.x;
	vec3 t = 1.0 - exp(-c);
	fragColor = TDOutputSwizzle(vec4(t, 1.0));
}
