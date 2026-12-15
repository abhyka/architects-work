"""
Export the venue's Blender materials for TouchDesigner's PBR MATs (13 Dec 2026).

Run:
  Blender --background Blender/venue_trimmed.blend --python Build/tools/blender/export_materials_td.py -- <abs>/Build/config/venue_materials.json

Writes one entry per material used by a render-visible object: base colour, metallic, roughness, specular level
and emission (colour x strength), read from the Principled BSDF. Values that Blender builds with node setups
(colour ramps, animated emission, the light fixtures' Emission shaders) cannot be read as one number, so they get
a fixed stand-in from OVERRIDES. venue/fbx_venue_callbacks reads this file after every FBX import.
"""

import bpy, json, sys

OVERRIDES = {
	'Frame_Pine_Wood': {'base': [0.32, 0.2, 0.1]},                 # wood ramp, middle tone
	'Hall_Wall_Anthracite': {'base': [0.045, 0.045, 0.05]},        # mix of two greys
	'Globe_Opal_White': {'emit': [0.75, 0.71, 0.66]},               # animated glow; soft enough to read as opal (venue/light_globe_* light the floor)
	'LED_Strip_White_Pulse': {'emit': [0.0, 0.0, 0.0]},             # replaced by venue/geo_led
	'Hall_ExitSign_Green': {'emit': [0.03, 0.55, 0.16]},            # strength 4 blew out to a flat cyan block in TD
	'Stone_Prism_Opal': {'emit': [0.04, 0.045, 0.05]},              # faint inner glow of the hanging stones
	'HallLight_RoundLED_Cool': {'base': [0, 0, 0], 'emit': [3.0, 3.2, 3.5], 'roughness': 1},
	'HallLight_Tube_Warm': {'base': [0, 0, 0], 'emit': [3.5, 3.0, 2.4], 'roughness': 1},
	'Plant_Leaf': {'base': [0.07, 0.25, 0.03], 'metallic': 0, 'roughness': 0.6, 'specular': 0.3, 'emit': [0, 0, 0]},
}


def rgb(v):
	return [round(float(x), 4) for x in v[:3]]


def main(path):
	used = set()
	for o in bpy.data.objects:
		if o.type in ('MESH', 'CURVE') and not o.hide_render:
			used.update(s.material.name for s in o.material_slots if s.material)
	out = {}
	for name in sorted(used):
		m = bpy.data.materials[name]
		e = {'base': [0.5, 0.5, 0.5], 'metallic': 0.0, 'roughness': 0.6, 'specular': 0.5, 'emit': [0, 0, 0]}
		b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None
		if b:
			def plain(k):
				i = b.inputs.get(k)
				return None if (i is None or i.is_linked) else i.default_value
			v = plain('Base Color');  e['base'] = rgb(v) if v is not None else e['base']
			bc = b.inputs.get('Base Color')
			if bc is not None and bc.is_linked and bc.links[0].from_node.type == 'TEX_IMAGE':
				e['base'] = [1.0, 1.0, 1.0]           # colour comes from the texture (TD multiplies base x map)
			for key, sock in (('metallic', 'Metallic'), ('roughness', 'Roughness'), ('specular', 'Specular IOR Level')):
				v = plain(sock)
				if v is not None: e[key] = round(float(v), 4)
			ec, es = plain('Emission Color'), plain('Emission Strength')
			if ec is not None and es is not None:
				e['emit'] = [round(c * float(es), 4) for c in ec[:3]]
		e.update(OVERRIDES.get(name, {}))
		out[name] = e
	for name, ov in OVERRIDES.items():               # leaves are geometry-nodes instances: not in the used list
		if name not in out:
			out[name] = dict({'base': [0.5, 0.5, 0.5], 'metallic': 0.0, 'roughness': 0.6, 'specular': 0.5, 'emit': [0, 0, 0]}, **ov)
	json.dump(out, open(path, 'w'), indent=1, sort_keys=True)
	print('wrote', len(out), 'materials to', path)


main(sys.argv[sys.argv.index('--') + 1])
