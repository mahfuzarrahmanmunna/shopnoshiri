"""Renders the starter catalogue: one 4:5 picture and one GLB per product.
usage: python render_products.py OUTDIR [--only a,b] [--samples N] [--size W]   (needs `pip install bpy==4.2.0`, Python 3.11)
"""
import bpy, math, sys, os, random
from mathutils import Vector
A = sys.argv; OUT = A[1]
opt = lambda k, d: A[A.index(k)+1] if k in A else d
ONLY = opt('--only', ''); SAMPLES = int(opt('--samples', 96)); W = int(opt('--size', 1000))

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c) + (1,)
TERRA, IVORY, INDIGO, CORAL, GOLD, LEAF, CANE, WOOD, PINK = '#B4532F', '#F1E7D3', '#232C86', '#EE5A3F', '#FFB21E', '#22684D', '#C9934E', '#7A4526', '#F29DB5'

def mat(color, rough=.5, metal=0, bump=0, scale=30, emit=0, coat=0, kind=None, color2=None, freq=8):
    m = bpy.data.materials.new('m'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']; I = b.inputs
    I['Base Color'].default_value = lin(color); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .08
    if emit: I['Emission Color'].default_value = lin(color); I['Emission Strength'].default_value = emit
    tc = n.new('ShaderNodeTexCoord')
    if kind:
        w = n.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = freq
        if kind == 'wood': w.inputs['Distortion'].default_value = 5; w.inputs['Detail'].default_value = 3; w.inputs['Detail Scale'].default_value = 1.2; w.bands_direction = 'Z'
        else: w.bands_direction = {'stripex': 'X', 'stripey': 'Y', 'stripez': 'Z'}[kind]
        r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = lin(color); r.color_ramp.elements[1].color = lin(color2)
        if kind != 'wood': r.color_ramp.interpolation = 'CONSTANT'; r.color_ramp.elements[1].position = .5
        l.new(tc.outputs['Object'], w.inputs['Vector']); l.new(w.outputs['Color'], r.inputs['Fac']); l.new(r.outputs['Color'], I['Base Color'])
    if bump:
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 6
        bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .03
        l.new(tc.outputs['Object'], t.inputs['Vector']); l.new(t.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], I['Normal'])
    return m

def smooth(p, n=7):
    q = [p[0]]+p+[p[-1]]; o = []
    for i in range(1, len(q)-2):
        a, b, c, d = q[i-1:i+3]
        for k in range(n):
            t = k/n; o.append(tuple(.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in (0, 1)))
    return o+[p[-1]]
PARTS = []
def mesh(v, f, m, sm=True):
    d = bpy.data.meshes.new('p'); d.from_pydata(v, [], f); d.validate(); d.update()
    if sm: d.polygons.foreach_set('use_smooth', [True]*len(d.polygons))
    o = bpy.data.objects.new('p', d); bpy.context.collection.objects.link(o); o.data.materials.append(m); PARTS.append(o); return o
def lathe(prof, m, seg=96, fl=None, sm=True, at=(0, 0, 0), thick=0):
    p = smooth(prof) if sm else prof
    if thick:  # hollow vessel: come back down the inside
        p = p + [(max(r-thick, .001), z) for r, z in reversed(p) if z > p[0][1]+thick] + [(.001, p[0][1]+thick)]
    v, f = [], []
    for r, z in p:
        for s in range(seg):
            a = 2*math.pi*s/seg; k = r*(fl(a, z) if fl else 1); v.append((at[0]+k*math.cos(a), at[1]+k*math.sin(a), at[2]+z))
    for i in range(len(p)-1):
        for s in range(seg):
            t = (s+1) % seg; f.append((i*seg+s, i*seg+t, (i+1)*seg+t, (i+1)*seg+s))
    f.append(tuple(reversed(range(seg)))); return mesh(v, f, m)
def box(sx, sy, sz, at, m, bev=.03, rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=(0, 0, rot)); o = bpy.context.object; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 5
        bpy.ops.object.modifier_apply(modifier='b'); bpy.ops.object.shade_smooth()
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.object.mode_set(mode='OBJECT')
    PARTS.append(o); return o
def tube(pts, r, m, cyc=False):
    c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 1 if r<.045 else 4; c.resolution_u = 5 if r<.045 else 12; c.use_fill_caps = True
    s = c.splines.new('NURBS'); s.points.add(len(pts)-1); s.use_endpoint_u = True; s.order_u = 4; s.use_cyclic_u = cyc
    for q, p in zip(s.points, pts): q.co = (*p, 1)
    o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); c.materials.append(m)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.convert(target='MESH')
    o = bpy.context.object; bpy.ops.object.shade_smooth(); PARTS.append(o); return o

# ---------------------------------------------------------------- products
def kolshi(c=TERRA):
    lathe([(.001,0),(.42,0),(.62,.12),(.88,.5),(.9,.82),(.66,1.15),(.34,1.34),(.28,1.5),(.36,1.64),(.5,1.72)], mat(c,.75,bump=.35,scale=26), thick=.05)
    for z,r in ((.98,.815),(1.04,.765)): lathe([(r-.02,z-.016),(r+.018,z),(r-.02,z+.016)], mat(IVORY,.8))
def moonjar():
    lathe([(.001,0),(.4,0),(.5,.06),(.92,.5),(1,.9),(.9,1.32),(.52,1.72),(.4,1.78),(.4,1.86)], mat(IVORY,.28,bump=.06,scale=5,coat=.6), thick=.05)
def fluted():
    lathe([(.001,0),(.46,0),(.5,.05),(.4,.5),(.46,1.1),(.68,1.6),(.6,1.95),(.44,2.1)], mat(INDIGO,.35,coat=.5), seg=288, fl=lambda a,z: 1+.055*abs(math.sin(a*9)), thick=.05)
def shiri():
    m = mat(CORAL,.6,bump=.12,scale=50); wax = mat('#FFF3DC',.5); fl = mat('#FFC46B',emit=6)
    for i in range(4):
        h = .32*(i+1); x = -.75+.5*i; box(.5,.62,h,(x,0,h/2),m,.012)
        lathe([(.1,h),(.16,h),(.16,h+.05),(.1,h+.05)], mat(GOLD,.25,metal=1), sm=False, at=(x,0,0))
        H = .62-.06*i; lathe([(.075,0),(.075,H),(.06,H+.02),(.001,H+.02)], wax, sm=False, at=(x,0,h+.03))
        lathe([(.001,0),(.028,.05),(.02,.12),(.001,.2)], fl, seg=24, at=(x,0,h+H+.07))
def lamp():
    lathe([(.001,0),(.5,0),(.52,.05),(.48,.1),(.14,.2),(.12,.8),(.12,1.15),(.001,1.15)], mat(GOLD,.3,coat=.6))
    lathe([(.96,1.05),(.98,1.12),(.84,1.5),(.48,1.78),(.001,1.86)], mat(GOLD,.3,coat=.6), thick=.0)
    lathe([(.94,1.06),(.82,1.46),(.46,1.72),(.001,1.8)], mat('#FFE6B0',emit=2.2))
    lathe([(.001,1.14),(.2,1.2),(.24,1.34),(.12,1.5),(.001,1.52)], mat('#FFF1CF',emit=9))
def mora():
    m = mat(CANE,.55,bump=.2,scale=40); k = mat('#8E5524',.6)
    N = 34
    R = lambda t: .74-.3*math.sin(math.pi*t)
    for s in (1,-1):
        for i in range(N):
            a0 = 2*math.pi*i/N; tube([(R(t)*math.cos(a0+s*t*1.5),R(t)*math.sin(a0+s*t*1.5),.06+t*1.2) for t in [j/7 for j in range(8)]],.021,m)
    for z,r,c in ((.06,.75,k),(.14,.72,k),(.66,.46,mat(CORAL,.6)),(.6,.46,mat(INDIGO,.6)),(.72,.46,mat(INDIGO,.6)),(1.18,.72,k),(1.27,.76,k)):
        tube([(r*math.cos(2*math.pi*i/24),r*math.sin(2*math.pi*i/24),z) for i in range(24)],.042,c,True)
    for i in range(13):
        r=.05+.055*i; tube([(r*math.cos(2*math.pi*j/24),r*math.sin(2*math.pi*j/24),1.3) for j in range(24)],.036,mat([CANE,CANE,CORAL,CANE,INDIGO][i%5],.6),True)
def kansa():
    b = mat('#D9A441',.2,metal=1,bump=.05,scale=70)
    lathe([(.001,.02),(1.02,.02),(1.14,.16),(1.17,.17),(1.16,.13),(1.05,0),(.001,0)], b, sm=False, seg=160)
    for x,y,s in ((-.5,.35,.9),(.5,.4,.9),(0,-.42,.78)):
        lathe([(.001,0),(.2*s,0),(.22*s,.04),(.36*s,.16),(.42*s,.36)], b, at=(x,y,.03), thick=.02)
    lathe([(.001,0),(.2,0),(.2,.04),(.23,.4),(.31,.86)], b, at=(1.35,-.28,0), thick=.02)
def mugs():
    for x,y,c,r in ((-.52,.12,CORAL,2.6),(.55,-.15,'#BFD4F4',-.5)):
        m=mat(c,.3,coat=.6,bump=.04,scale=8); lathe([(.001,0),(.38,0),(.44,.06),(.46,.4),(.45,.95)], m, at=(x,y,0), thick=.045)
        tube([(x+math.cos(r)*q,y+math.sin(r)*q,z) for q,z in ((.4,.8),(.6,.84),(.8,.7),(.8,.4),(.62,.2),(.4,.2))],.06,m)
def bowls():
    z=0
    for i,c in enumerate((INDIGO,'#4C6FD6','#A9C2F2','#F6EFE0')):
        s=1-.13*i; lathe([(.001,0),(.4*s,0),(.43*s,.06),(.8*s,.22),(1.02*s,.5)], mat(c,.3,coat=.5,bump=.05,scale=7), at=(0,0,z), thick=.04); z+=.15
def cushion():
    n=48; v=[]; f=[]
    for s in (1,-1):
        for i in range(n+1):
            for j in range(n+1):
                x,y=2*i/n-1,2*j/n-1; h=max(0,(1-x**4)*(1-y**4))**.55; pinch=1-.09*(1-abs(x*y)**.6)*(abs(x)**3+abs(y)**3)/2
                v.append((x*.95*pinch,s*.36*h*(1+.05*math.sin(5*x+3*y)),y*.95*pinch))
    k=(n+1)**2
    for s in (0,1):
        for i in range(n):
            for j in range(n):
                q=[s*k+i*(n+1)+j,s*k+(i+1)*(n+1)+j,s*k+(i+1)*(n+1)+j+1,s*k+i*(n+1)+j+1]; f.append(q if s else q[::-1])
    o=mesh(v,f,mat('#F6EFE0',.95,bump=.25,scale=120,kind='stripex',color2=LEAF,freq=1.75)); o.rotation_euler=(-.2,0,.12); o.location=(0,0,.9)
def throw():
    m=mat(PINK,.95,bump=.3,scale=90,kind='stripex',color2='#F8B9C8',freq=5); st=[mat(c,.9) for c in (INDIGO,IVORY,CORAL)]
    for i in range(5):
        dx=random.uniform(-.03,.03); box(1.9-.02*i,1.25,.17,(dx,0,.09+.165*i),m,.08,random.uniform(-.02,.02))
        for j in range(26):
            x=-.86+j*.069
            if j%2==0: box(.045,.012,.014,(x+dx,-.632,.06+.165*i),st[i%3],0); box(.045,.012,.014,(x+dx,-.632,.12+.165*i),st[(i+1)%3],0)
    top=.09+.165*4+.09
    for r in range(9):
        for j in range(24):
            a=2*math.pi*j/24
            if j%2==0 and r<6: box(.05,.016,.012,(math.cos(a)*(.09+.08*r),math.sin(a)*(.08+.075*r),top),st[r%3],0,a+math.pi/2)
def mirror():
    def arch(w,h,d,y,m):
        p=[(-w,0)]+[(w*math.cos(math.pi-a*math.pi/32),h+w*math.sin(a*math.pi/32)) for a in range(33)]+[(w,0)]
        n=len(p); v=[(x,y-d/2,z) for x,z in p]+[(x,y+d/2,z) for x,z in p]
        o=mesh(v,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m,False); o.rotation_euler=(-.1,0,-.12); return o
    arch(.82,1.35,.12,0,mat(LEAF,.4,coat=.4)); g=arch(.68,1.31,.02,-.062,mat('#EAF2FF',.02,metal=1)); g.location=(0,0,.06)
def table():
    m=mat('#5A2E17',.4,kind='wood',color2='#96592F',freq=1.6,coat=.25)
    lathe([(.001,0),(.5,0),(.52,.06),(.4,.14),(.16,.24),(.13,.34),(.24,.48),(.28,.58),(.2,.7),(.1,.8),(.15,.92),(.1,1.04),(.16,1.2),(.34,1.3),(.5,1.34)], m)
    lathe([(.001,1.33),(.86,1.33),(.9,1.36),(.9,1.42),(.86,1.45),(.001,1.45)], m, sm=False, seg=128)
def lantern():
    m=mat('#FFF0D2',.9,emit=.55); p=[]
    for i in range(45): t=i/44; p.append((.2+.52*math.sin(math.pi*t)**.6+(.022 if i%2 else 0),.35+t*1.75))
    lathe(p,m,sm=False); k=mat('#2A1B12',.5)
    for i in range(3):
        a=2*math.pi*i/3+.4; tube([(.18*math.cos(a),.18*math.sin(a),.4),(.3*math.cos(a),.3*math.sin(a),.2),(.44*math.cos(a),.44*math.sin(a),0)],.025,k)
    lathe([(.14,2.1),(.22,2.1),(.22,2.14),(.14,2.14)],k,sm=False)
def jug():
    m=mat('#8FB2EE',.28,coat=.7,bump=.05,scale=6)
    o=lathe([(.001,0),(.5,0),(.56,.06),(.66,.4),(.6,.8),(.4,1.15),(.36,1.4),(.46,1.62)], m, thick=.04)
    for v in o.data.vertices:
        if v.co.z>1.3 and v.co.x<0: k=(v.co.z-1.3)/.32*max(0,-v.co.x/.46)**4; v.co.x-=.24*k; v.co.z+=.1*k
    tube([(.36,0,1.45),(.6,0,1.56),(.95,0,1.36),(1,0,.9),(.8,0,.6),(.58,0,.6)],.065,m)
def pati():
    a=mat('#D9B26A',.6,kind='stripez',color2='#B98A3F',freq=3.2); pts=[]
    T=4.5; n=220; v=[]; f=[]
    for i in range(n+1):
        t=i/n*T*2*math.pi; r=.08+.052*t/ (2*math.pi)*2; v+= [(r*math.cos(t),r*math.sin(t),0),(r*math.cos(t),r*math.sin(t),2)]
    f=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]
    o=mesh(v,f,a); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.022; o.rotation_euler=(0,0,.6)
    for z,c in ((.5,CORAL),(1.5,INDIGO)): tube([(.575*math.cos(q/20*2*math.pi),.575*math.sin(q/20*2*math.pi),z) for q in range(20)],.03,mat(c,.8),True)

SKY,CO,MA,LI,PK,IN='#A9C7F3','#F2674B','#FFC02E','#C9B8F2','#F8B4C6','#2A339A'
CAT={'kolshi':(kolshi,SKY,0),'moonjar':(moonjar,CO,0),'fluted':(fluted,MA,0),'shiri':(shiri,PK,-.35),'lamp':(lamp,LI,0),'mora':(mora,SKY,0),'kansa':(kansa,IN,0),
 'mugs':(mugs,MA,0),'bowls':(bowls,PK,0),'cushion':(cushion,LI,0),'throw':(throw,MA,.35),'mirror':(mirror,CO,0),'table':(table,PK,0),'lantern':(lantern,IN,0),'jug':(jug,CO,-.2),'pati':(pati,LI,0)}

def go(k):
    global PARTS; PARTS=[]; random.seed(7)
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    fn,bg,rot=CAT[k]; fn()
    root=bpy.data.objects.new('root',None); sc.collection.objects.link(root)
    bpy.context.view_layer.update()
    for o in PARTS: o.parent=root
    P=[o.matrix_world@v.co for o in PARTS for v in o.data.vertices]
    lo=[min(p[i] for p in P) for i in range(3)]; hi=[max(p[i] for p in P) for i in range(3)]
    s=min(2.15/(hi[2]-lo[2]),2.0/max(hi[0]-lo[0],(hi[1]-lo[1])*.9)); root.scale=(s,s,s); root.location=(-(lo[0]+hi[0])/2*s,-(lo[1]+hi[1])/2*s,-lo[2]*s); root.rotation_euler=(0,0,rot)
    bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
    for o in PARTS: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{k}.glb',use_selection=True,export_apply=True,export_draco_mesh_compression_enable=False)
    H=(hi[2]-lo[2])*s
    m=mat(bg,.85,bump=.05,scale=60); PARTS=[]
    box(14,6,1,(0,1.2,-.5),m,.02); box(14,6,.9,(0,4.6,.45),m,.02); box(14,6,.9,(0,6.0,1.35),m,.02); box(14,1,14,(0,8,5),m,0); box(14,6,1,(0,-4.8,-1.15),m,.02); 
    bpy.ops.object.light_add(type='SUN'); L=bpy.context.object; L.data.energy=2.8; L.data.angle=.02; L.data.color=(1,.95,.86); L.rotation_euler=(math.radians(48),0,math.radians(-42))
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.82,.9,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.62
    bpy.ops.object.light_add(type='AREA',location=(-4,-4,5)); q=bpy.context.object; q.data.size=3; q.data.energy=90; q.rotation_euler=(Vector((0,0,1))-q.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(0,-11.4,3.5)); c=bpy.context.object; c.data.lens=122; c.data.sensor_width=36; tgt=Vector((0,0,max(.75,H*.48))); c.rotation_euler=(tgt-c.location).to_track_quat('-Z','Y').to_euler(); sc.camera=c
    c.data.sensor_fit='HORIZONTAL'
    sc.render.engine='CYCLES'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True; sc.cycles.max_bounces=6; sc.view_settings.view_transform='Standard'
    sc.render.resolution_x=W; sc.render.resolution_y=int(W*1.25); sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90; sc.render.filepath=f'{OUT}/{k}.jpg'; sc.render.threads_mode='FIXED'; sc.render.threads=11
    bpy.ops.render.render(write_still=True)
for k in CAT:
    if not ONLY or k in ONLY.split(','): go(k); print('DONE',k,flush=True)
