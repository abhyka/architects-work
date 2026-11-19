// glsl_density_pixel.glsl  -  growth / glsl_density (glslmultiTOP, pixel shader)
//
// Turns the webcam into the small DENSITY image the webcam growth mode feeds on
// (0 = nothing, 1 = grow here). Output is tiny (about 96 x 41); the input is averaged
// down by mipmapping, so each output pixel is the average of the camera area under it.
//
//   uMode 0  BRIGHTNESS  bright = grow. Simple; works in a dark room with a lit visitor.
//   uMode 1  DIFFERENCE  whatever differs from the captured empty-room frame = grow.
//                        Press Capture Background on /growth with nobody in view first.
//
// The camera is cropped to the canvas shape (7 x 3 m by default) so the figure isn't
// stretched, and mirrored so it behaves like a mirror for the visitor.
//
// Inputs:   0 = camera (null_cam)        1 = captured empty-room frame (null_bg)
// Uniforms: uMode, uThreshold (0..1, below = empty), uGain (contrast), uMirror (0/1),
//           uCanvas (canvas size in metres)

uniform float uMode;
uniform float uThreshold;
uniform float uGain;
uniform float uMirror;
uniform vec2  uCanvas;

out vec4 fragColor;

float Luma(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }

void main()
{
    // crop the camera to the canvas aspect ratio, centred
    vec2  camRes = uTD2DInfos[0].res.zw;
    float aCam   = camRes.x / max(camRes.y, 1.0);
    float aCan   = uCanvas.x / max(uCanvas.y, 1e-3);
    vec2  scale  = aCan > aCam ? vec2(1.0, aCam / aCan) : vec2(aCan / aCam, 1.0);
    vec2  uv     = 0.5 + (vUV.st - 0.5) * scale;
    if (uMirror > 0.5)
        uv.x = 1.0 - uv.x;

    vec3  cam = texture(sTD2DInputs[0], uv).rgb;
    float v;
    if (uMode < 0.5)
        v = Luma(cam);
    else
    {
        vec3 bg = texture(sTD2DInputs[1], uv).rgb;
        v = length(cam - bg) / 1.732;              // 0..1 colour distance from the empty room
    }

    float d = clamp((v - uThreshold) * uGain, 0.0, 1.0);
    fragColor = TDOutputSwizzle(vec4(d, d, d, 1.0));
}
