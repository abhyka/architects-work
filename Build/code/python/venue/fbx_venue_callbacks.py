"""
FBX COMP callbacks for venue/fbx_venue (13 Dec 2026).

Every Import rebuilds the imported network and resets its parameters, so the changes the venue preview needs
are made here, after each import:
- the three FBX projection planes do not render: venue's own geo_canvas / geo_zone / geo_hall5 carry the
  live projector images (the FBX planes have no texture coordinates);
- the lit part of the two corridor LED branches (splitGeoMat1) does not render: venue's geo_led draws the same
  geometry with the moving signal (mat_led);
- PBR materials (13 Dec, render fidelity): the FBX only brings Phong MATs. Next to each one a PBR MAT
  (pbr_<name>) is made with Blender's Principled BSDF values from config/venue_materials.json (written by
  tools/blender/export_materials_td.py), and the geometry is switched to it. PBR MATs use the environment light
  (venue/envlight_venue) and have proper roughness / metal highlights. The Phong MATs stay as a fallback
  (USE_PBR = False switches back on the next import, or run apply_materials(op('fbx_venue'), False)).
- Phong fallback settings kept: Ambient uses Diffuse (the FBX sets ambient to black) and the leaves' green
  (Blender picks each leaf's green from a ramp via Object Info, which FBX cannot carry).
"""

import json
from typing import List

HIDE = ('projection_canvas', 'projection_zone', 'projection_hall5_screen',
		'led_branch_hall4/splitGeoMat1', 'led_branch_hall5/splitGeoMat1')
LEAF = (0.07, 0.25, 0.03)      # middle stop of Blender's Plant_Leaf ramp (0.03,0.12,0.02 -> 0.22,0.45,0.06)
USE_PBR = True
MATERIALS = 'config/venue_materials.json'


def _lookup(table, name):
	"""TD renames Blender materials (Riging.001 -> Riging_001, duplicates get a number): find the entry."""
	if name in table:
		return table[name]
	for key, val in table.items():
		k = key.replace('.', '_')
		if name == k or name.rstrip('0123456789') == k.rstrip('0123456789') or name.startswith(k):
			return val
	return None


def apply_materials(comp, use_pbr=True):
	table = json.load(open(project.folder + '/' + MATERIALS))
	for m in comp.findChildren(type=phongMAT):
		geo = m.parent()
		m.par.ambdiff = True
		if m.name.startswith('Plant_Leaf'):
			m.par.diffr, m.par.diffg, m.par.diffb = LEAF
			m.par.specr, m.par.specg, m.par.specb = 0.03, 0.03, 0.03
		e = _lookup(table, m.name)
		if not use_pbr or e is None:
			geo.par.material = './' + m.name
			continue
		p = geo.op('pbr_' + m.name) or geo.create(pbrMAT, 'pbr_' + m.name)
		p.par.basecolorr, p.par.basecolorg, p.par.basecolorb = e['base']
		p.par.metallic = e['metallic']
		p.par.roughness = max(0.05, e['roughness'])
		p.par.specularlevel = e['specular']
		p.par.emitr, p.par.emitg, p.par.emitb = e['emit']
		if m.par.diffusemap.eval() is not None:      # texture TOPs sit next to the MATs inside the geometry COMP
			p.par.basecolormap = m.par.diffusemap.val
		if m.par.normalmap.eval() is not None:
			p.par.normalmap = m.par.normalmap.val
		geo.par.material = './' + p.name


def onImport(comp: fbxCOMP, allOps: List[OP], newOps: List[OP]):
	"""Called when an FBX file is imported."""
	for name in HIDE:
		g = comp.op(name)
		if g is not None:
			g.par.render = False
	apply_materials(comp, USE_PBR)
	return
