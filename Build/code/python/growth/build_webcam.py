"""build_webcam.py - one-shot builder for the webcam growth experiment (run once in TD).

Run in the Textport (Dialogs > Textport and DATs):
    exec(open(project.folder + '/code/python/growth/build_webcam.py').read())

Safe to run again: it skips anything that already exists.

It adds to /growth:
  - algo_webcam (textDAT synced to code/python/growth/algo_webcam.py)
  - 'webcam' in the Mode menu
  - a Webcam page: Density Mode (brightness / difference), Threshold, Gain, Mirror,
    Capture Background
  - the input chain:
      videodevicein_cam -> null_cam ----------------------> glsl_density -> null_density
                               \\-> null_bg (locked = empty-room frame) --/
    glsl_density (code/glsl/growth/glsl_density_pixel.glsl) crops to the canvas shape,
    mirrors, compares and shrinks to 96 x 41. GrowthExt reads null_density ~10x a second.
"""

g = op.Growth
log = []

def ensure_dat(name, path, lang, x, y):
    d = g.op(name)
    if d is None:
        d = g.create(textDAT, name)
        d.nodeX, d.nodeY = x, y
        log.append('created ' + name)
    d.par.language = lang
    d.par.file = path
    d.par.loadonstartpulse.pulse()
    d.par.syncfile = True
    return d

# 1) the algorithm
ensure_dat('algo_webcam', 'code/python/growth/algo_webcam.py', 'python', -400, -300)

# 2) Mode menu entry
m = g.par.Mode
if 'webcam' not in m.menuNames:
    m.menuNames = list(m.menuNames) + ['webcam']
    m.menuLabels = list(m.menuLabels) + ['Webcam (experiment)']
    log.append('added webcam to Mode')

# 3) Webcam page
pages = {p.name: p for p in g.customPages}
wp = pages.get('Webcam') or g.appendCustomPage('Webcam')
if not hasattr(g.par, 'Densitymode'):
    dm = wp.appendMenu('Densitymode', label='Density Mode')[0]
    dm.menuNames = ['brightness', 'difference']
    dm.menuLabels = ['Brightness', 'Difference from empty room']
    dm.val = 'brightness'
    t = wp.appendFloat('Threshold', label='Threshold')[0]; t.val = 0.25; t.normMin = 0; t.normMax = 1
    k = wp.appendFloat('Gain', label='Gain')[0]; k.val = 3.0; k.normMin = 0.5; k.normMax = 10
    mi = wp.appendToggle('Mirror', label='Mirror')[0]; mi.val = True
    wp.appendPulse('Capturebg', label='Capture Background')
    log.append('added Webcam page')

# 4) input chain
cam = g.op('videodevicein_cam')
if cam is None:
    cam = g.create(videodeviceinTOP, 'videodevicein_cam'); cam.nodeX, cam.nodeY = 0, -300
    log.append('created videodevicein_cam')
ncam = g.op('null_cam')
if ncam is None:
    ncam = g.create(nullTOP, 'null_cam'); ncam.nodeX, ncam.nodeY = 175, -300
    ncam.inputConnectors[0].connect(cam)
bg = g.op('null_bg')
if bg is None:
    bg = g.create(nullTOP, 'null_bg'); bg.nodeX, bg.nodeY = 350, -450
    bg.inputConnectors[0].connect(ncam)
    run("op.Growth.op('null_bg').lock = True", delayFrames=30)   # first frame = background
    log.append('created null_bg (locks itself in 30 frames)')

dens = g.op('glsl_density')
if dens is None:
    dens = g.create(glslmultiTOP, 'glsl_density'); dens.nodeX, dens.nodeY = 525, -300
    dens.inputConnectors[0].connect(ncam)
    dens.inputConnectors[1].connect(bg)
    if g.op('glsl_density_compute'):
        g.op('glsl_density_compute').destroy()
    log.append('created glsl_density')
pd = g.op('glsl_density_pixel')
pd.par.language = 'glsl'
pd.par.file = 'code/glsl/growth/glsl_density_pixel.glsl'
pd.par.loadonstartpulse.pulse()
pd.par.syncfile = True
dens.par.outputresolution = 'custom'
dens.par.resolutionw = 96
dens.par.resolutionh = 41
dens.par.format = 'rgba16float'
dens.par.inputfiltertype = 'mipmap'
dens.seq.vec.numBlocks = 5
for i, (nm, ex) in enumerate([('uMode', 'parent.Growth.par.Densitymode.menuIndex'),
                              ('uThreshold', 'parent.Growth.par.Threshold'),
                              ('uGain', 'parent.Growth.par.Gain'),
                              ('uMirror', 'parent.Growth.par.Mirror'),
                              ('uCanvas', None)]):
    getattr(dens.par, 'vec%dname' % i).val = nm
    if ex:
        getattr(dens.par, 'vec%dvaluex' % i).expr = ex
dens.par.vec4valuex.expr = 'parent.Growth.par.Canvasw'
dens.par.vec4valuey.expr = 'parent.Growth.par.Canvash'

nd = g.op('null_density')
if nd is None:
    nd = g.create(nullTOP, 'null_density'); nd.nodeX, nd.nodeY = 700, -300
    nd.inputConnectors[0].connect(dens)
for o in (ncam, bg, dens, nd):
    o.viewer = True

# 5) reload code that changed for this experiment
for n in ('network', 'algo_keystones', 'GrowthExt', 'parexec_growth'):
    if g.op(n):
        g.op(n).par.loadonstartpulse.pulse()
g.par.reinitextensions.pulse()

print('build_webcam:', '; '.join(log) or 'nothing new', '| errors:',
      {o.name: o.errors() for o in g.children if o.errors()})
print('Next: set Mode to "Webcam (experiment)" on /growth. For Difference mode, step out of view and press Capture Background.')
