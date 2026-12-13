"""
FBX COMP callbacks for venue/fbx_venue (13 Dec 2026).

Every Import rebuilds the imported network and resets its parameters, so the changes the venue preview needs
are made here, after each import:
- the three FBX projection planes do not render: venue's own geo_canvas / geo_zone / geo_hall5 carry the
  live projector images (the FBX planes have no texture coordinates);
- every imported Phong MAT gets Ambient uses Diffuse, otherwise light_ambient does nothing
  (the FBX sets the ambient colour to black);
- the leaves (Plant_Leaf) get the middle green of Blender's leaf ramp: Blender picks each leaf's green at random
  from a ramp (Object Info -> Color Ramp), which FBX cannot carry, so they arrived white;
- the lit part of the two corridor LED branches (splitGeoMat1) does not render: venue's geo_led draws the same
  geometry with the moving signal (mat_led).
"""

from typing import List

HIDE = ('projection_canvas', 'projection_zone', 'projection_hall5_screen',
		'led_branch_hall4/splitGeoMat1', 'led_branch_hall5/splitGeoMat1')
LEAF = (0.07, 0.25, 0.03)      # middle stop of Blender's Plant_Leaf ramp (0.03,0.12,0.02 -> 0.22,0.45,0.06)


def onImport(comp: fbxCOMP, allOps: List[OP], newOps: List[OP]):
	"""Called when an FBX file is imported."""
	for name in HIDE:
		g = comp.op(name)
		if g is not None:
			g.par.render = False
	for m in comp.findChildren(type=phongMAT):
		m.par.ambdiff = True
		if m.name.startswith('Plant_Leaf'):
			m.par.diffr, m.par.diffg, m.par.diffb = LEAF
			m.par.specr, m.par.specg, m.par.specb = 0.03, 0.03, 0.03
	return
