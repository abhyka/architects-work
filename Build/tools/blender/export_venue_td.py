"""export_venue_td.py - export the trimmed venue model as FBX for TouchDesigner (FBX COMP).

Run on the walkthrough file (15 Dec 2026: it is the one with lights, projection materials, the corridor branches
and Hall 5's three canvases all in place; venue_trimmed.blend alone lacks the light / projection materials):
    /Applications/Blender.app/Contents/MacOS/Blender --background Blender/venue_walkthrough.blend \
        --python Build/tools/blender/export_venue_td.py -- <abs path>/Blender/td/venue.fbx
The walkthrough's own helpers (walk-haze volume box, walk-target) are left out by name.

- Only geometry that renders (meshes + their empties), modifiers applied; no lights, cameras or zone markers:
  TD lights the scene itself.
- The projection planes (projection-canvas, projection-zone, projection-hall5-screen) are exported as plain
  geometry with their UVs; in TD they get render_v10's live outputs as texture.
- Textures are copied next to the FBX (path_mode COPY) so the export folder is self-contained.
- Axes: Blender Z up -> TD Y up (FBX default: up Y, forward -Z); metres stay metres (TD unit = 1 m).
"""
import bpy
import sys

out = sys.argv[sys.argv.index('--') + 1]
vl = bpy.context.view_layer

def renders(o):
    if o.name.startswith('walk-'):                 # walkthrough haze box and camera target
        return False
    if o.hide_render or not o.visible_get():
        return False
    return all(not c.hide_render for c in o.users_collection)

# the projection clips stay out of the export (TD textures those planes live); the .blend is not saved
for m in bpy.data.materials:
    if m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and nd.image.source == 'MOVIE':
                nd.image = None

# leaves on the green walls and the Hall 5 plants are geometry-nodes instances (one leaf, thousands of copies):
# FBX would write them empty, so they are made real geometry first (about 540k faces in all)
bpy.ops.object.select_all(action='DESELECT')
gn = [o for o in bpy.data.objects if o.type == 'MESH' and renders(o) and any(m.type == 'NODES' for m in o.modifiers)]
for o in gn:
    o.select_set(True)
if gn:
    ng = bpy.data.node_groups.new('td-realize', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi, go, rz = ng.nodes.new('NodeGroupInput'), ng.nodes.new('NodeGroupOutput'), ng.nodes.new('GeometryNodeRealizeInstances')
    ng.links.new(gi.outputs[0], rz.inputs[0])
    ng.links.new(rz.outputs[0], go.inputs[0])
    for o in gn:
        o.modifiers.new('td-realize', 'NODES').node_group = ng
    vl.objects.active = gn[0]
    bpy.ops.object.convert(target='MESH')
    print('EXPORT realized', len(gn), 'geometry-nodes objects:', sum(len(o.data.polygons) for o in gn), 'faces')

bpy.ops.object.select_all(action='DESELECT')
n = 0
for o in bpy.data.objects:
    if o.type in ('MESH', 'EMPTY', 'CURVE') and renders(o):
        o.select_set(True)
        n += 1
print('EXPORT selected', n, 'objects')

bpy.ops.export_scene.fbx(
    filepath=out, use_selection=True, object_types={'MESH', 'EMPTY', 'OTHER'},
    use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False,
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
    bake_anim=False, path_mode='COPY', embed_textures=False, add_leaf_bones=False)
print('EXPORT written', out)
