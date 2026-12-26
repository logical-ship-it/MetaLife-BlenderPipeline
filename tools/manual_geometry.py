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


def tapered_segment(name, start, end, radius_start, radius_end, mat=None, vertices=16):
    from mathutils import Vector
    a,b=Vector(start),Vector(end)
    d=b-a
    if d.length<=0 or min(radius_start,radius_end)<0 or max(radius_start,radius_end)<=0:
        raise ValueError("invalid tapered segment")
    bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=radius_start,radius2=radius_end,depth=d.length,location=(a+b)/2)
    o=bpy.context.object
    o.name=name
    o.rotation_euler=d.to_track_quat("Z","Y").to_euler()
    if mat: o.data.materials.append(mat)
    return o

def lathe(name, profile, segments=32, mat=None):
    if segments<3 or len(profile)<2 or any(r<=0 for r,z in profile):
        raise ValueError("invalid positive-radius profile")
    if any(b[1]<=a[1] for a,b in zip(profile,profile[1:])):
        raise ValueError("profile heights must increase")
    verts=[(r*math.cos(2*math.pi*i/segments),r*math.sin(2*math.pi*i/segments),z) for r,z in profile for i in range(segments)]
    faces=[(j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i) for j in range(len(profile)-1) for i in range(segments)]
    faces.extend([tuple(reversed(range(segments))),tuple(range((len(profile)-1)*segments,len(profile)*segments))])
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    o=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(o)
    if mat: mesh.materials.append(mat)
    return o

def crossed_cards(name, width, height, mat=None, count=3):
    if count<2: raise ValueError("at least two cards required")
    result=[]
    for i in range(count):
        o=card(f"{name}_{i:02d}",width,height,mat)
        o.rotation_euler.z=math.pi*i/count
        result.append(o)
    return result

def mesh_component(name, vertices, faces, mat=None):
    if not vertices or not faces or any(len(v)!=3 or not all(math.isfinite(x) for x in v) for v in vertices):
        raise ValueError("invalid vertices or faces")
    if any(len(f)<3 or len(set(f))!=len(f) or any(i<0 or i>=len(vertices) for i in f) for f in faces):
        raise ValueError("invalid face indices")
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    if mesh.validate(verbose=False):
        bpy.data.meshes.remove(mesh)
        raise ValueError("mesh required automatic correction")
    mesh.update()
    o=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(o)
    if mat: mesh.materials.append(mat)
    return o


def build_component(name, specification, materials):
    """Build an independent component from explicit operations; fail closed."""
    import inspect
    constructors={f.__name__:f for f in (box,beam,card,surface,cylinder,gable_roof,plank_deck,rope_curve,tapered_segment,lathe,crossed_cards,mesh_component,irregular_rock,wheel)}
    if specification.get("adapter_spec"):
        raise ValueError("Unresolved adapter: "+name)
    params=specification.get("geometry_parameters")
    if not isinstance(params,dict):
        raise ValueError("Missing geometry: "+name)
    operations=params.get("operations") if specification.get("constructor")=="component_operations" else [{"constructor":specification.get("constructor"),"parameters":params}]
    if not isinstance(operations,list) or not operations:
        raise ValueError("Empty operations: "+name)
    prepared=[]
    for i,op in enumerate(operations):
        fn=constructors.get(op.get("constructor"))
        if fn is None:
            raise ValueError("Unsupported constructor: "+str(op.get("constructor")))
        key=op.get("material") or specification.get("material")
        if key not in materials:
            raise ValueError("Missing material: "+str(key))
        kwargs=dict(op["parameters"])
        kwargs.update(name=f"{name}_{i:03d}",mat=materials[key])
        inspect.signature(fn).bind(**kwargs)
        prepared.append((fn,kwargs))
    result=[]
    before=set(bpy.data.objects)
    try:
        for fn,kwargs in prepared:
            output=fn(**kwargs)
            result.extend(output if isinstance(output,list) else [output])
        if not result:
            raise ValueError("No generated objects")
        return result
    except Exception:
        for obj in list(bpy.data.objects):
            if obj not in before:
                bpy.data.objects.remove(obj,do_unlink=True)
        raise

def alpha_foliage(name, image_path, width, height, count=3):
    """Requires a real authored alpha texture; no placeholder fallback."""
    mat=textured_material(name+"_material",image_path,alpha=True)
    return crossed_cards(name,width,height,mat,count)

def sprite_sequence(name, image_paths, width, height, fps, loop=True):
    """Create a camera-facing card source with an explicit image sequence."""
    import os
    if not image_paths or fps<=0 or any(not os.path.isfile(p) for p in image_paths):
        raise ValueError("Missing sprite frames or invalid frame rate")
    mat=textured_material(name+"_material",image_paths[0],alpha=True)
    node=next(n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE")
    node.image.source="SEQUENCE"
    node.image_user.frame_duration=len(image_paths)
    node.image_user.use_cyclic=loop
    node.image_user.use_auto_refresh=True
    obj=card(name,width,height,mat)
    obj["sequence_fps"]=fps
    obj["sequence_frames"]=len(image_paths)
    obj["sequence_requires_contiguous_filenames"]=True
    return obj


def irregular_rock(name, center, size, seed, mat=None):
    import random
    if min(size)<=0: raise ValueError("invalid rock size")
    rng=random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=center)
    o=bpy.context.object
    o.name=name
    for v in o.data.vertices:
        f=rng.uniform(.78,1.12)
        for i in range(3): v.co[i]*=size[i]*.5*f
    o.data.update()
    if mat: o.data.materials.append(mat)
    return o

def wheel(name, center, radius, width, spokes, mat=None):
    if min(radius,width)<=0 or spokes<3: raise ValueError("invalid wheel")
    x,y,z=center
    pts=[(x+radius*math.cos(2*math.pi*i/48),y,z+radius*math.sin(2*math.pi*i/48)) for i in range(49)]
    result=[rope_curve(name+"_rim",pts,width*.45,mat)]
    result.append(beam(name+"_hub",(x,y-width,z),(x,y+width,z),width*1.5,width*1.5,mat))
    for i in range(spokes):
        t=2*math.pi*i/spokes
        result.append(beam(name+"_spoke_"+str(i),(x,y,z),(x+radius*math.cos(t),y,z+radius*math.sin(t)),width*.45,width*.45,mat))
    return result

def pbr_image_material(name, maps, roughness=.8):
    import os
    required={"base_color","normal","roughness"}
    if not required.issubset(maps) or any(not os.path.isfile(p) for p in maps.values()):
        raise ValueError("Missing authored PBR maps")
    m=material(name,(1,1,1,1),roughness)
    nodes=m.node_tree.nodes
    links=m.node_tree.links
    p=nodes.get("Principled BSDF")
    for key,path in maps.items():
        t=nodes.new("ShaderNodeTexImage")
        t.label=key
        t.image=bpy.data.images.load(path,check_existing=False)
        t.image.colorspace_settings.name="sRGB" if key=="base_color" else "Non-Color"
        if key=="normal":
            n=nodes.new("ShaderNodeNormalMap")
            links.new(t.outputs["Color"],n.inputs["Color"])
            links.new(n.outputs["Normal"],p.inputs["Normal"])
        elif key in {"base_color","roughness","metallic"}:
            links.new(t.outputs["Color"],p.inputs[{"base_color":"Base Color","roughness":"Roughness","metallic":"Metallic"}[key]])
    return m
