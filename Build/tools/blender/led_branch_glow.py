"""LED look for the corridor branches (15 Dec 2026, Halim: "use an emissive material on the branches to have
an LED look").

The strip material `LED_Strip_White_Pulse` lit only small LED-chip dots, and only while the signal pulse
passed (about 1 % brightness in between), so in Cycles the branches read as pale plastic. This makes the
strip a continuous diffuser: a steady glow everywhere (BASE) with the pulse brighter on top (unchanged
wave, x 15), no chip dots, and no diffuse colour (pure emission, so the strip doesn't look lit grey).

Only the Blender renders change: the three.js viewer swaps this material for its own LED wave shader, and
TouchDesigner builds its LED material itself (`mat_led`).

  Blender --background Blender/venue_walkthrough.blend --python Build/tools/blender/led_branch_glow.py -- [--base 4] [--save]
  (also exec'd by render_client_mockups.py, in memory)
"""
import bpy, sys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
BASE = float(argv[argv.index('--base') + 1]) if '--base' in argv else 4.0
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

# pulse: ramp x 15 + BASE (steady glow between pulses)
n['Math.013'].inputs[2].default_value = BASE

bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
bsdf.inputs['Emission Color'].default_value = (1.0, 0.96, 0.9, 1.0)
print('LED_GLOW base', BASE)

if SAVE:
	bpy.ops.wm.save_mainfile()
