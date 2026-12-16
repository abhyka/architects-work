"""Stylised visitors for the client renders (15 Dec 2026).

Faceless mannequins (a joint skeleton turned into a body by Blender's Skin modifier, then smoothed),
in three poses: 'reach' (a hand on a keystone's top), 'walk' and 'stand'. No downloaded models.
Used by render_client_mockups.py; positions are Blender world metres (z up).
"""
import math
import bpy
from mathutils import Vector

COLLECTION = 'people'

CLOTHES = {   # muted visitor clothing, so the projection stays the brightest thing in the frame
    'charcoal': (0.035, 0.035, 0.04),
    'navy': (0.03, 0.04, 0.07),
    'sand': (0.30, 0.25, 0.19),
    'grey': (0.22, 0.22, 0.23),
    'olive': (0.09, 0.10, 0.06),
}
SKIN = (0.22, 0.21, 0.2)  # neutral mannequin head and hands

RADII = {'pelvis': (.16, .11), 'spine': (.14, .10), 'chest': (.175, .115), 'neck': (.05, .05),
         'hip': (.085, .085), 'knee': (.058, .058), 'ankle': (.042, .042), 'toe': (.04, .035),
         'shoulder': (.055, .055), 'elbow': (.042, .042), 'wrist': (.03, .03), 'hand': (.038, .02)}
BONES = [('pelvis', 'spine'), ('spine', 'chest'), ('chest', 'neck')]
for s in 'LR':
    BONES += [('pelvis', 'hip' + s), ('hip' + s, 'knee' + s), ('knee' + s, 'ankle' + s), ('ankle' + s, 'toe' + s),
              ('chest', 'shoulder' + s), ('shoulder' + s, 'elbow' + s), ('elbow' + s, 'wrist' + s), ('wrist' + s, 'hand' + s)]


def _sym(d):
    """Joints given for the left side (x < 0) also get their mirrored right side, unless set."""
    out = dict(d)
    for k, v in d.items():
        if k.endswith('L') and k[:-1] + 'R' not in d:
            out[k[:-1] + 'R'] = (-v[0], v[1], v[2])
    return out


# local frame: facing +y, z up, feet on z = 0; height about 1.75 m
STAND = _sym({'pelvis': (0, 0, .98), 'spine': (0, .01, 1.15), 'chest': (0, 0, 1.33), 'neck': (0, 0, 1.5),
              'head': (0, .01, 1.63),
              'hipL': (-.09, 0, .92), 'kneeL': (-.095, .02, .5), 'ankleL': (-.1, -.02, .09), 'toeL': (-.11, .13, .04),
              'shoulderL': (-.19, 0, 1.42), 'elbowL': (-.22, -.02, 1.13), 'wristL': (-.235, .03, .86),
              'handL': (-.235, .05, .78)})
WALK = dict(STAND)
WALK.update({'pelvis': (0, 0, .96),
             'kneeL': (-.095, .13, .5), 'ankleL': (-.1, .25, .09), 'toeL': (-.1, .37, .05),
             'kneeR': (.095, -.06, .49), 'ankleR': (.1, -.24, .15), 'toeR': (.1, -.13, .03),
             'elbowR': (.22, .08, 1.14), 'wristR': (.23, .18, .9), 'handR': (.23, .23, .83),
             'elbowL': (-.22, -.1, 1.14), 'wristL': (-.23, -.17, .9), 'handL': (-.23, -.2, .82)})
REACH = dict(STAND)
REACH.update({'spine': (0, .03, 1.15), 'chest': (0, .07, 1.32), 'neck': (0, .11, 1.47), 'head': (0, .15, 1.59),
              'shoulderL': (-.19, .08, 1.4), 'shoulderR': (.19, .08, 1.4),
              'elbowL': (-.22, .07, 1.11), 'wristL': (-.23, .1, .85), 'handL': (-.23, .12, .77)})


def _material(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = 0.75
    return m


def _two_bone(S, T, l1, l2, bend):
    """Elbow position for an arm from S to T, bending toward `bend`."""
    d = T - S
    D = min(d.length, l1 + l2 - 1e-3)
    f = d.normalized()
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    side = (bend - f * bend.dot(f)).normalized()
    return S + f * x + side * h, S + f * D


def _collection():
    c = bpy.data.collections.get(COLLECTION)
    if not c:
        c = bpy.data.collections.new(COLLECTION)
        bpy.context.scene.collection.children.link(c)
    return c


def person(name, pos, facing, pose='stand', clothes='charcoal', reach_to=None, scale=1.0):
    """Add one visitor. pos = feet (x, y); facing = direction (x, y) they look; reach_to = world point
    for the right hand (pose 'reach')."""
    J = {k: Vector(v) for k, v in {'stand': STAND, 'walk': WALK, 'reach': REACH}[pose].items()}
    ang = math.atan2(facing[1], facing[0]) - math.pi / 2
    if reach_to is not None:   # right arm: two-bone reach to the target, in the local frame
        c, s = math.cos(-ang), math.sin(-ang)
        t = Vector(reach_to) - Vector((pos[0], pos[1], 0))
        t = Vector((c * t.x - s * t.y, s * t.x + c * t.y, t.z)) / scale
        S = J['shoulderR']
        hand_dir = (t - S).normalized()
        wrist_t = t - hand_dir * 0.07
        J['elbowR'], J['wristR'] = _two_bone(S, wrist_t, .29, .26, Vector((1, -.3, -.8)))
        J['handR'] = J['wristR'] + (hand_dir + Vector((0, 0, -.4))).normalized() * 0.08
    names = [k for k in J if k != 'head']
    idx = {k: i for i, k in enumerate(names)}
    me = bpy.data.meshes.new(name)
    me.from_pydata([J[k] * scale for k in names], [(idx[a], idx[b]) for a, b in BONES], [])
    col = _collection()
    body = bpy.data.objects.new(name, me)
    col.objects.link(body)
    skin = body.modifiers.new('skin', 'SKIN')
    skin.use_smooth_shade = True
    sv = me.skin_vertices[0].data
    for k, i in idx.items():
        base = k.rstrip('LR') if k not in RADII else k
        r = RADII.get(base, (.04, .04))
        sv[i].radius = (r[0] * scale, r[1] * scale)
        sv[i].use_root = (k == 'pelvis')
    sub = body.modifiers.new('smooth', 'SUBSURF')
    sub.levels, sub.render_levels = 1, 2
    body.data.materials.append(_material('person_' + clothes, CLOTHES[clothes]))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    head = bpy.context.active_object
    head.name = name + '-head'
    for cc in head.users_collection:
        cc.objects.unlink(head)
    col.objects.link(head)
    head.scale = (.085 * scale, .1 * scale, .115 * scale)
    head.location = J['head'] * scale
    bpy.ops.object.shade_smooth()
    head.data.materials.append(_material('person_skin', SKIN))
    head.parent = body
    body.location = (pos[0], pos[1], 0.0)
    body.rotation_euler = (0, 0, ang)
    return body


def lid_point(stone, direction, inset=0.05):
    """A point on a keystone's top, `inset` m in from its centre along `direction` (x, y); and the centre."""
    o = bpy.data.objects[f'keystone-0{stone}-sensor-lid']
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    c = Vector((sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8, 0))
    top = max(v.z for v in bb)
    d = Vector((direction[0], direction[1], 0)).normalized()
    return Vector((c.x + d.x * inset, c.y + d.y * inset, top - 0.02)), c


def holding(name, stone, side_dir, clothes, dist=0.6):
    """A visitor standing on `side_dir` (x, y) of a keystone, facing it, right hand on its top."""
    sd = Vector((side_dir[0], side_dir[1], 0)).normalized()
    hand, c = lid_point(stone, sd)
    left = Vector((sd.y, -sd.x, 0))        # facing -sd, the person's left is this
    feet = c + sd * dist + left * 0.16     # step left so the right shoulder is over the hand
    return person(name, (feet.x, feet.y), (-sd.x, -sd.y), 'reach', clothes, reach_to=hand)


def fill(at, look_at, power=220.0, size=3.0):
    """A soft, dim area light from the camera side, so visitors are not flat silhouettes."""
    if 'people-fill' in bpy.data.objects:
        return bpy.data.objects['people-fill']
    ld = bpy.data.lights.new('people-fill', 'AREA')
    ld.energy, ld.size, ld.color = power, size, (1.0, 0.95, 0.9)
    o = bpy.data.objects.new('people-fill', ld)
    _collection().objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(look_at) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    return o
