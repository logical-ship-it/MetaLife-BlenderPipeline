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
