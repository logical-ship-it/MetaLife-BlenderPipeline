"""Generic local Blender geometry primitives; synthetic development only."""
import math
import bpy

def material(name, rgba, roughness=0.8, metallic=0.0):
    if len(rgba)!=4 or not all(0<=v<=1 for v in rgba):
        raise ValueError("RGBA must be normalized")
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=rgba
    p.inputs["Roughness"].default_value=roughness
    p.inputs["Metallic"].default_value=metallic
    return m

def box(name, center, size, mat=None, bevel=0.0):
    if min(size)<=0: raise ValueError("positive dimensions required")
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o=bpy.context.object
    o.name=name
    o.dimensions=size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat: o.data.materials.append(mat)
    if bevel:
        b=o.modifiers.new("Edge bevel","BEVEL")
        b.width=min(bevel,min(size)*0.2)
        b.segments=3
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

def beam(name, start, end, width, depth, mat=None):
    from mathutils import Vector
    a,b=Vector(start),Vector(end)
    d=b-a
    if d.length<=0: raise ValueError("zero length beam")
    o=box(name,(a+b)/2,(width,depth,d.length),mat)
    o.rotation_euler=d.to_track_quat("Z","Y").to_euler()
    return o

def card(name, width, height, mat=None):
    if min(width,height)<=0: raise ValueError("positive dimensions required")
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(-width/2,0,0),(width/2,0,0),(width/2,0,height),(-width/2,0,height)],[],[(0,1,2,3)])
    mesh.update()
    uv=mesh.uv_layers.new(name="UVMap")
    for i,p in enumerate([(0,0),(1,0),(1,1),(0,1)]): uv.data[i].uv=p
    o=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(o)
    if mat: mesh.materials.append(mat)
    return o

def surface(name, width, depth, mat=None):
    if min(width,depth)<=0: raise ValueError("positive dimensions required")
    bpy.ops.mesh.primitive_plane_add(size=1)
    o=bpy.context.object
    o.name=name
    o.dimensions=(width,depth,0)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if mat: o.data.materials.append(mat)
    return o


def cylinder(name, center, radius, depth, mat=None, vertices=24):
    if min(radius,depth)<=0 or vertices<3: raise ValueError("invalid cylinder")
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=center)
    o=bpy.context.object
    o.name=name
    if mat: o.data.materials.append(mat)
    return o

def gable_roof(name, center, width, depth, rise, mat=None):
    if min(width,depth,rise)<=0: raise ValueError("invalid roof")
    w,d=width/2,depth/2
    verts=[(-w,-d,0),(w,-d,0),(0,-d,rise),(-w,d,0),(w,d,0),(0,d,rise)]
    faces=[(0,2,1),(3,4,5),(0,1,4,3),(0,3,5,2),(1,2,5,4)]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    o=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(o)
    o.location=center
    if mat: mesh.materials.append(mat)
    return o

def plank_deck(name, center, width, length, thickness, count, gap, mat=None):
    if count<1 or min(width,length,thickness)<=0 or gap<0: raise ValueError("invalid deck")
    pitch=length/count
    if gap>=pitch: raise ValueError("gap exceeds pitch")
    x,y,z=center
    return [box(f"{name}_{i:03d}",(x,y-length/2+(i+0.5)*pitch,z),(width,pitch-gap,thickness),mat,0.01) for i in range(count)]

def rope_curve(name, points, radius, mat=None):
    if len(points)<2 or radius<=0: raise ValueError("invalid curve")
    c=bpy.data.curves.new(name,"CURVE")
    c.dimensions="3D"
    c.bevel_depth=radius
    c.bevel_resolution=3
    s=c.splines.new("POLY")
    s.points.add(len(points)-1)
    for p,xyz in zip(s.points,points): p.co=(*xyz,1)
    o=bpy.data.objects.new(name,c)
    bpy.context.collection.objects.link(o)
    if mat: c.materials.append(mat)
    return o

def textured_material(name, image_path, roughness=0.8, alpha=False):
    m=material(name,(1,1,1,1),roughness)
    nodes=m.node_tree.nodes
    p=nodes.get("Principled BSDF")
    t=nodes.new("ShaderNodeTexImage")
    t.image=bpy.data.images.load(image_path,check_existing=True)
    m.node_tree.links.new(t.outputs["Color"],p.inputs["Base Color"])
    if alpha:
        m.node_tree.links.new(t.outputs["Alpha"],p.inputs["Alpha"])
        m.surface_render_method="DITHERED"
    return m
