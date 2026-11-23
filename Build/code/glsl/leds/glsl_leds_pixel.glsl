// glsl_leds_pixel.glsl - /leds/glsl_leds (GLSL Multi TOP)
// One output pixel per LED: the main canvas sampled at that LED's position.
// input 0: LED data image (r = u, g = v, b = touch pulse 0-1 or white level,
//          a = 1 sample the canvas, 2 = b is a direct white level (corridor), 0 = padding)
// input 1: main canvas (loop with the network on top)
uniform vec4 uAccent;   // accent colour for touched keystones
uniform float uGain;    // brightness from the experience state (reactive mode)

out vec4 fragColor;

void main()
{
	vec4 d = texelFetch(sTD2DInputs[0], ivec2(gl_FragCoord.xy), 0);
	if (d.a < 0.5) {                       // padding after the last LED
		fragColor = TDOutputSwizzle(vec4(0.0));
		return;
	}
	if (d.a > 1.5) {                       // corridor signal look: plain white level
		fragColor = TDOutputSwizzle(vec4(vec3(d.b), 1.0));
		return;
	}
	vec3 c = texture(sTD2DInputs[1], d.rg).rgb * uGain;
	c = mix(c, uAccent.rgb, clamp(d.b, 0.0, 1.0));
	fragColor = TDOutputSwizzle(vec4(c, 1.0));
}
