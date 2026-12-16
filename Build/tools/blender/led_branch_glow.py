"""LED look for the corridor branches (15 Dec 2026, Halim: "use an emissive material on the branches to have
an LED look").

The strip material `LED_Strip_White_Pulse` lit only small LED-chip dots, and only while the signal pulse
passed (about 1 % brightness in between), so in Cycles the branches read as pale plastic. This makes the
strip a continuous diffuser: a steady glow everywhere (BASE) with the pulse brighter on top (unchanged
wave, x 15), no chip dots, and no diffuse colour (pure emission, so the strip doesn't look lit grey).

16 Dec 2026 (Halim: "make LEDs black when they are not working and send a smooth 'signal' moving towards them every now
and then"): BASE is 0 and the pulse is a smooth wave, one every PERIOD seconds. viewer/venue/index.html has the same
numbers in its LED shader.

Only the Blender renders change: the three.js viewer swaps this material for its own LED wave shader, and
TouchDesigner builds its LED material itself (`mat_led`).

  Blender --background Blender/venue_walkthrough.blend --python Build/tools/blender/led_branch_glow.py -- [--base 0] [--save]
  (also exec'd by render_client_mockups.py, in memory)
"""
import bpy, sys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
BASE = float(argv[argv.index('--base') + 1]) if '--base' in argv else 0.0
SAVE = '--save' in argv

m = bpy.data.materials['LED_Strip_White_Pulse']
nt = m.node_tree
n = nt.nodes
bsdf = n['Principled BSDF']

# chip-dot mask (Math.008 -> Math.014): replace with a constant 1, so the whole strip glows
mask = n['Math.014']
for l in list(mask.inputs[0].links):
	nt.links.remove(l)
mask.inputs[0].default_value = 1.0; mask.inputs[1].default_value = 1.0; mask.inputs[2].default_value = 0.0

# signal: black between signals, a smooth wave (eased tail and front, no hard edge) from the entrance toward each hall.
# The wave's centre runs from LEAD before the branch to LEAD after it in TRAVEL seconds, then dark until PERIOD.
PERIOD, TRAVEL, LENGTH, LEAD, TAIL, FRONT, PEAK = 11.0, 7.0, 18.0, 0.35, 0.42, 0.26, 9.0      # s, s, m, shares of LENGTH
n['Math.013'].inputs[1].default_value = PEAK; n['Math.013'].inputs[2].default_value = BASE
n['walk_period'].inputs[1].default_value = PERIOD
n['walk_offset'].inputs[1].default_value = (1 + 2 * LEAD) * PERIOD / TRAVEL
n['walk_offset'].inputs[2].default_value = -LEAD - 0.5                # the ramp's peak sits at 0.5
# smoothstep ^ 4: bright light clips to white, so the fade has to be steep in numbers to look soft on screen
wave = lambda x: (lambda q: (q * q * (3 - 2 * q)) ** 4)(max(0.0, 1 - (0.5 - x) / TAIL if x < 0.5 else 1 - (x - 0.5) / FRONT))
keys = [0.5 - TAIL * (1 - i / 12) for i in range(13)] + [0.5 + FRONT * (i + 1) / 10 for i in range(10)]
cr = n['Color Ramp'].color_ramp; cr.interpolation = 'LINEAR'
while len(cr.elements) > 1: cr.elements.remove(cr.elements[-1])
cr.elements[0].position = keys[0]; cr.elements[0].color = (0, 0, 0, 1)
for x in keys[1:]:
	v = wave(x); cr.elements.new(x).color = (v, v, v, 1)

bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
bsdf.inputs['Emission Color'].default_value = (1.0, 0.96, 0.9, 1.0)
print('LED_GLOW base', BASE)

if SAVE:
	bpy.ops.wm.save_mainfile()
