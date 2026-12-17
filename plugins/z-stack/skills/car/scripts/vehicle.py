"""Blender helpers. Use on a working copy with separate moving meshes."""
import bpy
from math import radians
from mathutils import Vector

def control(root, name):
    if name not in root:
        root[name] = 0.0
        root.id_properties_ui(name).update(min=0., max=1., soft_min=0., soft_max=1.)
        root.update_tag()
        bpy.context.view_layer.update()

def variable(driver, root, name, symbol):
    control(root,name)
    v=driver.variables.new()
    v.name=symbol
    v.type='SINGLE_PROP'
    v.targets[0].id=root
    v.targets[0].data_path='["'+name+'"]'

def hinge(root, name, parts, pin, axis, degrees):
    """World-space pin and axis, signed travel. Pass top-level moving parts only."""
    if not parts or not degrees or Vector(axis).length < 1e-6:
        raise ValueError(name)
    if name in root or root in parts or any(o.parent not in (None,root) for o in parts):
        raise ValueError('Use a new control and detached or root-parented parts')
    bpy.context.view_layer.update()
    pivot=bpy.data.objects.new('Hinge '+name,None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.parent=root
    pivot.matrix_parent_inverse=root.matrix_world.inverted()
    pivot.location=pin
    pivot.rotation_mode='XYZ'
    pivot.delta_rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    bpy.context.view_layer.update()
    for o in parts:
        world=o.matrix_world.copy()
        o.parent=pivot
        o.matrix_parent_inverse=pivot.matrix_world.inverted()
        o.matrix_world=world
    d=pivot.driver_add('rotation_euler',2).driver
    d.type='SCRIPTED'
    variable(d,root,name,'travel')
    d.expression=f'travel * {radians(degrees)!r}'
    return pivot

def lamp(root, socket, levels, flash=False):
    """Bind a scalar emission socket. Shared tail/stop gets the brighter active level."""
    if not levels or socket.is_linked:
        raise ValueError('Use a free scalar strength socket')
    d=socket.driver_add('default_value').driver
    d.type='SCRIPTED'
    terms=[]
    for i,(name,power) in enumerate(levels.items()):
        variable(d,root,name,'v'+str(i))
        terms.append(f'v{i} * {float(power)!r}')
    d.expression=terms[0] if len(terms)==1 else 'max('+','.join(terms)+')'
    if flash:
        d.expression='('+d.expression+') * (1 if frame % 24 < 12 else 0)'
