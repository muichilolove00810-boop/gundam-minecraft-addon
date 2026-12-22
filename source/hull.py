import bmesh, numpy as np
from mathutils import Vector
def hull(pts):
    bm=bmesh.new()
    for p in {tuple(np.round(p,6)) for p in pts}: bm.verts.new(p)
    r=bmesh.ops.convex_hull(bm,input=bm.verts[:])
    kill=[v for v in {*r['geom_interior'],*r['geom_unused']} if isinstance(v,bmesh.types.BMVert)]
    if kill: bmesh.ops.delete(bm,geom=kill,context='VERTS')
    bmesh.ops.dissolve_limit(bm,angle_limit=.02,verts=bm.verts[:],edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    return bm
