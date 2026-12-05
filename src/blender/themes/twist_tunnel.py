#!/usr/bin/env python3
"""
Twist Tunnel theme (VJ-style neon tunnels that randomly twist and turn):
A seeded random 3D path (smooth yaw/pitch wander + spiral twist + radius breathing) is
swept into a tunnel and the camera flies through it with look-ahead and banking.
Three looks (clip_idx % 3):
  Mode 0: Green neon wireframe lattice tunnel
  Mode 1: Magenta/cyan organic "liquid" contour-blob tunnel
  Mode 2: Pink/amber LED-dot tunnel
"""


def generate_scene(ctx: dict = None) -> str:
    return '''
# =========================================================================
# TWIST TUNNEL — randomly twisting & turning neon VJ tunnels
# =========================================================================
from mathutils import Vector, Matrix

if cam.constraints:
    for c_old in list(cam.constraints):
        cam.constraints.remove(c_old)

cam_data.clip_start = 0.08
cam_data.clip_end = 400.0
cam_data.lens = 20.0

try:
    scene.view_settings.view_transform = 'Standard'
except Exception:
    pass
scene.display.shading.light = 'FLAT'
scene.display.shading.color_type = 'OBJECT'
scene.display.shading.show_cavity = False
scene.display.shading.background_type = 'VIEWPORT'
scene.display.shading.background_color = (0.0, 0.0, 0.0)

tt_mode = clip_idx % 3
tt_rng = random.Random(c_seed * 613 + 17)
tt_fps = float(max(1, scene.render.fps))
tt_dur = max(0.5, float(total_f) / tt_fps)

TT_DS = 0.5                                   # path sample spacing
TT_SPEED = 13.0                               # world units / second
TT_LOOK = 14.0                                # look-ahead distance
TT_LEN = TT_SPEED * tt_dur + TT_LOOK + 30.0
TT_N = int(TT_LEN / TT_DS) + 2

# ---- Random path: smooth yaw/pitch wander built from random sinusoids --------
def tt_waves(n):
    return [(tt_rng.uniform(0.012, 0.09), tt_rng.uniform(0, 6.283), tt_rng.uniform(0.35, 1.0)) for _ in range(n)]

tt_yaw_w = tt_waves(4)
tt_pit_w = tt_waves(3)
tt_rad_ph = tt_rng.uniform(0, 6.283)
tt_twist_w = tt_waves(2)
tt_yaw_amp = tt_rng.uniform(0.05, 0.09)     # max turn rate rad/unit (radius >= ~12)
tt_pit_amp = tt_rng.uniform(0.02, 0.05)

tt_pts, tt_T, tt_Nv, tt_Bv, tt_twist, tt_rad = [], [], [], [], [], []
yaw, pit = 0.0, 0.0
pos = Vector((0.0, 0.0, 0.0))
Nvec = Vector((0.0, 0.0, 1.0))
tw = 0.0
for i in range(TT_N):
    s = i * TT_DS
    yr = sum(a * math.sin(f * s + p) for f, p, a in tt_yaw_w) / 1.9 * tt_yaw_amp
    pr = sum(a * math.sin(f * s + p) for f, p, a in tt_pit_w) / 1.5 * tt_pit_amp - 0.02 * pit
    yaw += yr * TT_DS
    pit = max(-0.8, min(0.8, pit + pr * TT_DS))
    T = Vector((-math.cos(pit) * math.sin(yaw), math.cos(pit) * math.cos(yaw), math.sin(pit)))
    Nvec = Nvec - Nvec.dot(T) * T
    if Nvec.length < 1e-4:
        Nvec = Vector((0.0, 0.0, 1.0)) - T.z * T
    Nvec.normalize()
    Bvec = T.cross(Nvec)
    tw += TT_DS * sum(a * math.sin(f * s + p) for f, p, a in tt_twist_w) * 0.18
    tt_pts.append(pos.copy()); tt_T.append(T.copy()); tt_Nv.append(Nvec.copy()); tt_Bv.append(Bvec.copy())
    tt_twist.append(tw)
    tt_rad.append(3.1 + 0.55 * math.sin(s * 0.06 + tt_rad_ph) + 0.25 * math.sin(s * 0.17 + 1.3))
    pos = pos + T * TT_DS

def tt_lerp_idx(fi):
    fi = max(0.0, min(TT_N - 1.001, fi))
    i0 = int(fi); t = fi - i0
    return i0, t

def tt_surf(fi, th, rscale=1.0):
    """Point on the tunnel wall at fractional path index fi and angle th."""
    i0, t = tt_lerp_idx(fi)
    p = tt_pts[i0].lerp(tt_pts[i0 + 1], t)
    n = tt_Nv[i0].lerp(tt_Nv[i0 + 1], t)
    b = tt_Bv[i0].lerp(tt_Bv[i0 + 1], t)
    r = (tt_rad[i0] * (1 - t) + tt_rad[i0 + 1] * t) * rscale
    a = th + tt_twist[i0] * (1 - t) + tt_twist[i0 + 1] * t
    return p + (n * math.cos(a) + b * math.sin(a)) * r

def tt_surf_radius(fi):
    i0, t = tt_lerp_idx(fi)
    return tt_rad[i0] * (1 - t) + tt_rad[i0 + 1] * t

def tt_make_obj(name, bm, color, wire=None):
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    foreground_col.objects.link(obj)
    obj.color = color
    if wire:
        mod = obj.modifiers.new("Wire", "WIREFRAME")
        mod.thickness = wire
        mod.use_replace = True
    return obj

# ---- Palettes per look ----------------------------------------------------
if tt_mode == 0:
    tt_pal = [(0.30, 1.0, 0.45, 1.0), (0.10, 1.0, 0.85, 1.0), (0.75, 1.0, 0.20, 1.0), (0.30, 0.65, 1.0, 1.0)][(clip_idx // 3 + master_seed) % 4]
elif tt_mode == 1:
    tt_pal = [((1.0, 0.10, 0.85, 1.0), (0.20, 0.95, 1.0, 1.0), (1.0, 0.55, 0.95, 1.0)),
              ((0.20, 0.95, 1.0, 1.0), (1.0, 0.10, 0.85, 1.0), (0.55, 0.80, 1.0, 1.0)),
              ((1.0, 0.45, 0.10, 1.0), (1.0, 0.10, 0.45, 1.0), (1.0, 0.85, 0.30, 1.0))][(clip_idx // 3 + master_seed) % 3]
else:
    tt_pal = [((1.0, 0.12, 0.60, 1.0), (1.0, 0.70, 0.12, 1.0), (1.0, 0.30, 0.20, 1.0)),
              ((0.15, 0.80, 1.0, 1.0), (1.0, 0.20, 0.70, 1.0), (0.55, 0.45, 1.0, 1.0)),
              ((1.0, 0.25, 0.10, 1.0), (1.0, 0.85, 0.15, 1.0), (1.0, 0.45, 0.45, 1.0))][(clip_idx // 3 + master_seed) % 3]

# ---- Geometry ---------------------------------------------------------------
if tt_mode == 0:
    # Wireframe lattice: rings + spiralling longitudinals (twist makes the lattice corkscrew)
    SIDES = 16
    bm = bmesh.new()
    rows = []
    step = 2
    for i in range(0, TT_N - 1, step):
        rows.append([bm.verts.new(tt_surf(float(i), 2.0 * math.pi * k / SIDES)) for k in range(SIDES)])
    for j in range(len(rows) - 1):
        for k in range(SIDES):
            k2 = (k + 1) % SIDES
            bm.faces.new((rows[j][k], rows[j][k2], rows[j + 1][k2], rows[j + 1][k]))
    tt_make_obj("TTLattice", bm, tt_pal, wire=0.055)
    # Brighter inner second skin (slightly smaller, offset, doubled-up lattice)
    bm2 = bmesh.new()
    rows2 = []
    for i in range(0, TT_N - 1, 4):
        rows2.append([bm2.verts.new(tt_surf(float(i), 2.0 * math.pi * (k + 0.5) / 8 + 0.4, 0.93)) for k in range(8)])
    for j in range(len(rows2) - 1):
        for k in range(8):
            k2 = (k + 1) % 8
            bm2.faces.new((rows2[j][k], rows2[j][k2], rows2[j + 1][k2], rows2[j + 1][k]))
    tt_make_obj("TTLattice2", bm2, (min(1.0, tt_pal[0] + 0.45), min(1.0, tt_pal[1] + 0.45), min(1.0, tt_pal[2] + 0.45), 1.0), wire=0.03)

elif tt_mode == 1:
    # Organic contour tunnel: many wobbly closed outlines drawn on the tunnel wall
    bms = [bmesh.new() for _ in range(3)]
    n_blobs = int(TT_LEN * 3.2)
    for _ in range(n_blobs):
        fi_c = tt_rng.uniform(0, TT_N - 2)
        th_c = tt_rng.uniform(0, 2 * math.pi)
        r0 = tt_rng.uniform(0.25, 0.95)
        w = tt_rng.uniform(0.03, 0.055)
        K = 18
        ph = [tt_rng.uniform(0, 6.283) for _ in range(3)]
        am = [tt_rng.uniform(0.10, 0.28), tt_rng.uniform(0.05, 0.18), tt_rng.uniform(0.02, 0.1)]
        fr = tt_rng.choice([(2, 3, 5), (2, 4, 6), (1, 3, 4)])
        Rw = tt_surf_radius(fi_c)
        outer, inner = [], []
        bmx = bms[tt_rng.choice([0, 0, 1, 2])]
        for k in range(K):
            a = 2.0 * math.pi * k / K
            rr = r0 * (1.0 + sum(am[q] * math.sin(fr[q] * a + ph[q]) for q in range(3)))
            for (lst, ro) in ((outer, rr + w), (inner, rr - w)):
                fi = fi_c + (ro * math.cos(a)) / TT_DS
                th = th_c + (ro * math.sin(a)) / Rw
                lst.append(bmx.verts.new(tt_surf(fi, th, 0.995)))
        for k in range(K):
            k2 = (k + 1) % K
            bmx.faces.new((outer[k], outer[k2], inner[k2], inner[k]))
    for ci, bmx in enumerate(bms):
        tt_make_obj("TTBlobs" + str(ci), bmx, tt_pal[ci])

else:
    # LED dot tunnel: staggered grid of dots on the wall, colour-banded
    SIDES = 40
    bms = [bmesh.new() for _ in range(3)]
    ring_step = 1
    for i in range(0, TT_N - 1, ring_step):
        for k in range(SIDES):
            th = 2.0 * math.pi * (k + 0.5 * (i % 2)) / SIDES
            c = tt_surf(float(i), th, 0.995)
            Rw = tt_surf_radius(float(i))
            e_t = (tt_surf(float(i) + 1.0, th, 0.995) - tt_surf(float(i) - 1.0, th, 0.995)).normalized()
            e_s = (tt_surf(float(i), th + 0.05, 0.995) - tt_surf(float(i), th - 0.05, 0.995)).normalized()
            band = (int(i * 0.07 + math.sin(th * 2.0) * 1.5) + (k // 8)) % 3
            rad = 0.17 * (0.65 + 0.35 * math.sin(i * 0.31 + k * 0.9))
            bmx = bms[band]
            vs = [bmx.verts.new(c + (e_t * math.cos(a) + e_s * math.sin(a)) * rad)
                  for a in [2.0 * math.pi * q / 6 for q in range(6)]]
            bmx.faces.new(vs)
    for ci, bmx in enumerate(bms):
        tt_make_obj("TTDots" + str(ci), bmx, tt_pal[ci])

# ---- Camera: constant-speed fly-through with look-ahead and random banking ----
tt_bank_w = tt_waves(3)

def tt_pos_at(dist):
    return tt_lerp_idx(dist / TT_DS)

def tt_point(dist):
    i0, t = tt_pos_at(dist)
    return tt_pts[i0].lerp(tt_pts[i0 + 1], t)

for f in range(1, total_f + 1):
    u_f = (f - 1) / float(max(1, total_f - 1))
    d = 6.0 + u_f * TT_SPEED * tt_dur
    p = tt_point(d)
    aim = tt_point(d + TT_LOOK)
    i0, t = tt_pos_at(d)
    up = tt_Nv[i0].lerp(tt_Nv[i0 + 1], t)
    fwd = (aim - p).normalized()
    up = (up - up.dot(fwd) * fwd).normalized()
    bank = 0.9 * sum(a * math.sin(f_ * d + ph_) for f_, ph_, a in tt_bank_w) + tt_twist[i0]
    right = fwd.cross(up).normalized()
    up = (up * math.cos(bank) + right * math.sin(bank)).normalized()
    right = fwd.cross(up).normalized()
    rot = Matrix(((right.x, up.x, -fwd.x), (right.y, up.y, -fwd.y), (right.z, up.z, -fwd.z)))
    cam.rotation_mode = 'XYZ'
    cam.location = p
    cam.rotation_euler = rot.to_euler()
    cam_data.lens = 20.0 + 2.5 * math.sin(u_f * math.pi * 6.0)
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_euler', frame=f)
    cam_data.keyframe_insert('lens', frame=f)
'''
