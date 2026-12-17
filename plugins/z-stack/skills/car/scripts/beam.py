"""Procedural studio light patterns for the two pairs of sedanSport projectors.

Lights follow the local -Z axis. The Normal texture coordinate on Cycles spot
lights supplies a local unit light ray. Positive Y slopes down in this rig,
and positive X points toward the driver's side. No external data required.
"""
from math import pi, radians
import bpy


def _profile(light, dipped):
    light.use_nodes = True
    tree = light.node_tree
    tree.nodes.clear()
    def node(kind, label, x, y):
        n = tree.nodes.new('ShaderNode' + kind)
        n.label = label
        n.location = (x,y)
        n.width = 168
        return n

    def feed(n, *inputs):
        for i, source in enumerate(inputs):
            if isinstance(source, (int, float, tuple)):
                n.inputs[i].default_value = source
            else:
                tree.links.new(source, n.inputs[i])
        return n.outputs[0] if n.outputs else None

    def op(operation, label, x, y, *items, clamp=False):
        n = node('Math', label, x, y)
        n.operation = operation
        n.use_clamp = clamp
        return feed(n, *items)

    coords = node('TexCoord', 'Local ray', -1560, 420)
    split = node('SeparateXYZ', 'Ray slopes', -1330, 420)
    feed(split, coords.outputs['Normal'])
    left, down = split.outputs[0], split.outputs[1]

    def lobe(name, row, spread, height, dip, pan):
        u = op('MULTIPLY_ADD',name + ' • width',-1040,row,left,1/spread,-pan/spread)
        v = op('MULTIPLY_ADD',name + ' • height',-1040,row-230,down,1/height,-dip/height)
        vv = op('MULTIPLY',name + ' • elevation²',-800,row-230,v,v)
        r2 = op('MULTIPLY_ADD',name + ' • radius²',-558,row,u,u,vv)
        base = op('ADD',name + ' • falloff',-333,row,r2,1.0)
        return op('POWER',name + ' • profile',-105,row,base,-2.0)

    if dipped:
        spot = lobe('Hot spot',720,.188,.048,.041,-.024)
        fan = lobe('Horizontal fan',168,.614,.108,.077,0.0)
        elbow = op('MULTIPLY_ADD','Passenger rise',-1040,-437,left,-6.0,.28,clamp=True)
        rim = op('MULTIPLY_ADD','Shield edge',-794,-437,elbow,-.026,.021)
        dist = op('SUBTRACT','Cutoff distance',-553,-437,down,rim)
        t = op('MULTIPLY_ADD','Soft cutoff',-319,-437,dist,62,.5,clamp=True)
        edge = node('ValToRGB','Projector dispersion', -58,-437)
        edge.width=285
        ramp = edge.color_ramp
        ramp.interpolation='EASE'
        ramp.elements[0].color=(.0014,.0015,.0023,1)
        ramp.elements[1].color=(1,.99,.948,1)
        for offset,color in [(.28,(.022,.064,.214,1)),(.58,(.351,.63,1.0,1)),(.88,(.975,.99,1.0,1))]:
            ramp.elements.new(offset).color=color
        tint = feed(edge,t)
        gain = .445
    else:
        spot = lobe('Long throw',720,.097,.061,.008,0.0)
        fan = lobe('Fill',168,.267,.15,.017,0.0)
        tint = (.959,.99,1,1)
        gain = .255

    strength = op('MULTIPLY_ADD','Fill ratio',235,482,fan,gain,spot)
    em = node('Emission','Projector',487,425)
    result = feed(em,tint,strength)
    feed(node('OutputLight','Light output',709,425),result)


def create(low_positions, high_positions):
    """Return two lists of enabled lights, ordered left then right.

    Pass the world-space centres of the lens faces in metres. Use light
    power for brightness and rotate the object to direct the beam.
    """
    def pair(dipped, positions):
        lights=[]
        for side, coord in zip(('L','R'), positions):
            name = ('Low beam' if dipped else 'High beam') + ' • ' + side
            data = bpy.data.lights.new(name,'SPOT')
            data.energy = 4900 if dipped else 8900
            data.color = (.873,.932,1.0)
            data.spot_size = radians(119 if dipped else 81)
            data.spot_blend = .84
            data.shadow_soft_size = .012 if dipped else .009
            _profile(data,dipped)
            obj = bpy.data.objects.new(name,data)
            bpy.context.collection.objects.link(obj)
            obj.location = (coord[0],coord[1]-.029,coord[2])
            inward = radians(2.6 if dipped else 1.1)
            obj.rotation_euler = (-pi/2,0,-inward if side=='L' else inward)
            lights.append(obj)
        return lights
    return pair(True,low_positions),pair(False,high_positions)
