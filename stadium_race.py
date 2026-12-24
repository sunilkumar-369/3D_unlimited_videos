"""
12.5-Second 16:9 Photorealistic Stadium Racing Photo-Finish (Blender 4.2 LTS Cycles T4 GPU)
- Metallic Red Racer (Woman Driver) vs Metallic Blue Racer (Man Driver)
- Neck-and-neck sprint -> EXACT simultaneous tie at the checkered finish line -> Stadium crowd erupts cheering!
- 1920x1080, 24 fps (300 frames), Cycles GPU + Denoiser + AgX Cinematic Color
"""
import bpy
import math
import random

random.seed(42)

# --- Reset Scene ---
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# --- Render & Cycles Setup (Auto-tunes for GitHub Actions CPU or Local GPU) ---
import os

QUALITY = os.environ.get('RENDER_QUALITY', 'fast_preview').strip().lower()
QUALITY_PRESETS = {
    'fast_preview': (1280, 720, 12, 0.08, 3),
    'hd_balanced':  (1280, 720, 24, 0.05, 4),
    'full_hd':      (1920, 1080, 32, 0.04, 5),
}
RES_X, RES_Y, SAMPLES, ADAPTIVE_THRESH, MAX_BOUNCES = QUALITY_PRESETS.get(
    QUALITY, QUALITY_PRESETS['fast_preview']
)

OUT_DIR = os.path.abspath(os.environ.get('OUTPUT_FRAMES_DIR', 'output/frames'))
os.makedirs(OUT_DIR, exist_ok=True)

scene.render.engine = 'CYCLES'
scene.render.resolution_x = RES_X
scene.render.resolution_y = RES_Y
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start = int(os.environ.get('START_FRAME', '1'))
scene.frame_end = int(os.environ.get('END_FRAME', '300'))
scene.render.filepath = os.path.join(OUT_DIR, 'frame_')
scene.render.image_settings.file_format = 'PNG'

scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = ADAPTIVE_THRESH
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
scene.cycles.max_bounces = MAX_BOUNCES
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2

# Use GPU if available, otherwise use all CPU cores cleanly
scene.cycles.device = 'CPU'
scene.render.threads_mode = 'AUTO'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for dev_type in ('OPTIX', 'CUDA'):
        prefs.compute_device_type = dev_type
        prefs.get_devices()
        if any(d.type != 'CPU' for d in prefs.devices):
            for d in prefs.devices:
                d.use = (d.type != 'CPU')
            scene.cycles.device = 'GPU'
            print(f'Cycles GPU enabled via {dev_type}')
            break
except Exception:
    pass

print(f'Render config: {RES_X}x{RES_Y}, {SAMPLES} samples, frames {scene.frame_start}-{scene.frame_end}, device={scene.cycles.device}')

try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    scene.view_settings.view_transform = 'Filmic'
scene.view_settings.exposure = 0.25

# --- Night Stadium Sky World ---
world = bpy.data.worlds.new('StadiumNightWorld')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.012, 0.020, 0.048, 1.0)
bg.inputs['Strength'].default_value = 0.45


# --- Procedural PBR Materials (Blender 4.2 Safe) ---
def make_pbr(name, color, metallic=0.0, roughness=0.4, coat=0.0, emission=None, em_strength=0.0, transmission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.04
    if 'Transmission Weight' in bsdf.inputs and transmission > 0:
        bsdf.inputs['Transmission Weight'].default_value = transmission
    if emission and 'Emission Color' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = (*emission, 1.0)
        bsdf.inputs['Emission Strength'].default_value = em_strength
    return mat


def make_asphalt_material():
    mat = bpy.data.materials.new('WetAsphaltTrack')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord')

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 28.0
    noise.inputs['Detail'].default_value = 10.0

    wet = nt.nodes.new('ShaderNodeTexNoise')
    wet.inputs['Scale'].default_value = 2.2
    wet.inputs['Detail'].default_value = 4.0

    col_ramp = nt.nodes.new('ShaderNodeValToRGB')
    col_ramp.color_ramp.elements[0].position = 0.25
    col_ramp.color_ramp.elements[0].color = (0.035, 0.038, 0.045, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.78
    col_ramp.color_ramp.elements[1].color = (0.095, 0.10, 0.11, 1.0)

    rough_ramp = nt.nodes.new('ShaderNodeValToRGB')
    rough_ramp.color_ramp.elements[0].position = 0.35
    rough_ramp.color_ramp.elements[0].color = (0.14, 0.14, 0.14, 1.0)  # glossy floodlight reflection
    rough_ramp.color_ramp.elements[1].position = 0.65
    rough_ramp.color_ramp.elements[1].color = (0.58, 0.58, 0.58, 1.0)

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.15

    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], wet.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], col_ramp.inputs['Fac'])
    nt.links.new(wet.outputs['Fac'], rough_ramp.inputs['Fac'])
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(col_ramp.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(rough_ramp.outputs['Color'], bsdf.inputs['Roughness'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_checker_material():
    mat = bpy.data.materials.new('CheckeredFinish')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    chk = nt.nodes.new('ShaderNodeTexChecker')
    chk.inputs['Scale'].default_value = 14.0
    chk.inputs['Color1'].default_value = (0.95, 0.95, 0.95, 1.0)
    chk.inputs['Color2'].default_value = (0.02, 0.02, 0.02, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.35
    nt.links.new(tc.outputs['Generated'], chk.inputs['Vector'])
    nt.links.new(chk.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


mat_asphalt = make_asphalt_material()
mat_checker = make_checker_material()
mat_red_car = make_pbr('RedCarPaint', (0.82, 0.03, 0.02), metallic=0.62, roughness=0.12, coat=1.0)
mat_blue_car = make_pbr('BlueCarPaint', (0.02, 0.24, 0.85), metallic=0.65, roughness=0.12, coat=1.0)
mat_carbon = make_pbr('CarbonAero', (0.03, 0.03, 0.035), metallic=0.2, roughness=0.25, coat=0.7)
mat_alloy = make_pbr('ChromeAlloy', (0.85, 0.87, 0.92), metallic=0.96, roughness=0.14)
mat_rubber = make_pbr('RaceRubber', (0.02, 0.02, 0.024), metallic=0.0, roughness=0.75)
mat_windshield = make_pbr('ClearWindshield', (0.85, 0.92, 1.0), metallic=0.0, roughness=0.05, transmission=0.82)
mat_headlight = make_pbr('LEDHeadlight', (1.0, 0.97, 0.9), emission=(1.0, 0.96, 0.88), em_strength=24.0)
mat_taillight = make_pbr('LEDTaillight', (1.0, 0.04, 0.02), emission=(1.0, 0.05, 0.02), em_strength=20.0)
mat_white_line = make_pbr('WhiteLine', (0.92, 0.92, 0.92), roughness=0.45)
mat_curb_red = make_pbr('CurbRed', (0.82, 0.05, 0.04), roughness=0.55)
mat_concrete = make_pbr('StadiumConcrete', (0.18, 0.19, 0.22), roughness=0.82)
mat_steel = make_pbr('GantrySteel', (0.20, 0.22, 0.26), metallic=0.85, roughness=0.35)
mat_flood_bulb = make_pbr('FloodBulb', (1.0, 0.98, 0.92), emission=(1.0, 0.96, 0.88), em_strength=45.0)
mat_finish_glow = make_pbr('FinishNeon', (0.1, 1.0, 0.45), emission=(0.1, 1.0, 0.45), em_strength=18.0)
mat_gold_spark = make_pbr('GoldConfetti', (1.0, 0.82, 0.12), metallic=0.85, roughness=0.18, emission=(1.0, 0.72, 0.08), em_strength=6.0)

# Driver Materials (Woman in Red Car vs Man in Blue Car)
mat_skin = make_pbr('DriverSkin', (0.76, 0.55, 0.42), roughness=0.55)
mat_woman_helmet = make_pbr('WomanHelmet', (0.96, 0.96, 0.98), metallic=0.25, roughness=0.12, coat=1.0)
mat_woman_accent = make_pbr('WomanMagenta', (0.95, 0.12, 0.48), metallic=0.2, roughness=0.25)
mat_woman_hair = make_pbr('WomanPonytail', (0.06, 0.035, 0.02), roughness=0.65)
mat_man_helmet = make_pbr('ManHelmet', (0.05, 0.06, 0.08), metallic=0.4, roughness=0.18, coat=0.9)
mat_man_accent = make_pbr('ManGold', (0.95, 0.72, 0.10), metallic=0.85, roughness=0.22)
mat_visor = make_pbr('TintedVisor', (0.04, 0.08, 0.14), metallic=0.75, roughness=0.06, coat=1.0)


def add_box(name, loc, scale, mat, rot=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if bevel > 0:
        b = obj.modifiers.new('Bevel', 'BEVEL')
        b.width = bevel
        b.segments = 2
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    return obj


# --- STEP 1: STADIUM TRACK, CURBS, CHECKERED FINISH LINE & GANTRY ---
FINISH_X = 72.0  # Cars race along +X from x = -45 -> x = +105, crossing FINISH_X at Frame 230!

# Long asphalt straightaway
track = add_box('RaceTrack', (30.0, 0.0, -0.10), (220.0, 14.0, 0.20), mat_asphalt, bevel=0.0)
# Track edge white lines & center dashed line
add_box('LeftEdgeLine', (30.0, 6.2, 0.008), (220.0, 0.22, 0.01), mat_white_line, bevel=0.0)
add_box('RightEdgeLine', (30.0, -6.2, 0.008), (220.0, 0.22, 0.01), mat_white_line, bevel=0.0)
for dx in range(-50, 120, 8):
    add_box(f'CenterDash_{dx}', (dx, 0.0, 0.008), (3.5, 0.18, 0.01), mat_white_line, bevel=0.0)

# Red & white alternating racing curbs on both edges
for cx in range(-50, 120, 4):
    cmat = mat_curb_red if ((cx // 4) % 2 == 0) else mat_white_line
    add_box(f'CurbL_{cx}', (cx, 6.9, 0.04), (3.95, 0.9, 0.09), cmat, bevel=0.01)
    add_box(f'CurbR_{cx}', (cx, -6.9, 0.04), (3.95, 0.9, 0.09), cmat, bevel=0.01)

# Checkered Finish Line Strip across the track at FINISH_X
add_box('FinishLineStrip', (FINISH_X, 0.0, 0.015), (2.4, 12.6, 0.012), mat_checker, bevel=0.0)

# Overhead Stadium Finish Gantry Arch
add_box('GantryPillarL', (FINISH_X, 8.2, 4.2), (0.7, 0.7, 8.4), mat_steel, bevel=0.04)
add_box('GantryPillarR', (FINISH_X, -8.2, 4.2), (0.7, 0.7, 8.4), mat_steel, bevel=0.04)
add_box('GantryCrossbar', (FINISH_X, 0.0, 7.6), (1.3, 17.6, 1.5), mat_steel, bevel=0.05)
add_box('GantryLEDStrip', (FINISH_X - 0.68, 0.0, 7.6), (0.08, 15.8, 0.45), mat_finish_glow, bevel=0.01)
add_box('GantryLEDStripBack', (FINISH_X + 0.68, 0.0, 7.6), (0.08, 15.8, 0.45), mat_finish_glow, bevel=0.01)


# --- STEP 2: TIERED STADIUM GRANDSTANDS + 320 ANIMATED CHEERING SPECTATORS ---
crowd_mats = [
    make_pbr('CrowdRed', (0.85, 0.12, 0.14), roughness=0.75),
    make_pbr('CrowdBlue', (0.12, 0.35, 0.88), roughness=0.75),
    make_pbr('CrowdGold', (0.95, 0.75, 0.12), roughness=0.75),
    make_pbr('CrowdWhite', (0.88, 0.88, 0.90), roughness=0.75),
    make_pbr('CrowdTeal', (0.10, 0.72, 0.68), roughness=0.75),
]

# Grandstand tiers along both sides near the finish stretch (x = -10 .. +100)
for side in (-1, 1):
    # Concrete safety barrier wall
    add_box(f'Barrier_{side}', (45.0, side * 8.4, 0.65), (140.0, 0.45, 1.3), mat_concrete, bevel=0.03)
    for tier in range(6):
        ty = side * (10.2 + tier * 1.45)
        tz = 0.85 + tier * 0.95
        add_box(f'Stand_{side}_{tier}', (45.0, ty, tz), (120.0, 1.4, 0.9), mat_concrete, bevel=0.02)

# Animated Cheering Audience (jump excitedly when cars approach & erupt after finish line!)
crowd_group_even = bpy.data.objects.new('CrowdGroupEven', None)
crowd_group_odd = bpy.data.objects.new('CrowdGroupOdd', None)
scene.collection.objects.link(crowd_group_even)
scene.collection.objects.link(crowd_group_odd)

spec_idx = 0
for side in (-1, 1):
    for tier in range(5):
        ty = side * (10.2 + tier * 1.45)
        tz = 1.65 + tier * 0.95
        for sx in range(8, 96, 3):
            if random.random() < 0.22:
                continue
            jx = sx + random.uniform(-0.7, 0.7)
            cmat = crowd_mats[spec_idx % len(crowd_mats)]
            parent_grp = crowd_group_even if (spec_idx % 2 == 0) else crowd_group_odd

            # Stylized spectator torso + head + raised cheering arms
            bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.68, vertices=8, location=(jx, ty, tz))
            body = bpy.context.active_object
            body.data.materials.append(cmat)
            body.parent = parent_grp

            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, segments=8, ring_count=6, location=(jx, ty, tz + 0.48))
            head = bpy.context.active_object
            head.data.materials.append(mat_skin)
            head.parent = parent_grp
            spec_idx += 1

# Animate both crowd groups jumping up & cheering wildly around & after finish (Frames 210-300)!
for grp, phase in ((crowd_group_even, 0), (crowd_group_odd, 5)):
    grp.location.z = 0.0
    grp.keyframe_insert(data_path='location', index=2, frame=1)
    grp.keyframe_insert(data_path='location', index=2, frame=195)
    for f in range(205 + phase, 301, 10):
        amp = 0.36 if f >= 225 else 0.16
        grp.location.z = amp
        grp.keyframe_insert(data_path='location', index=2, frame=f)
        grp.location.z = 0.0
        grp.keyframe_insert(data_path='location', index=2, frame=min(300, f + 5))


# --- STEP 3: BUILD HERO RACING CARS + VISIBLE WOMAN & MAN DRIVERS ---
def build_racer(name, paint_mat, is_woman_driver=True):
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)

    # Low sculpted aerodynamic chassis (Subdivided smooth coupe/open-cockpit speedster so driver is clearly visible!)
    chassis = add_box(f'{name}_Chassis', (0.0, 0.0, 0.48), (4.45, 1.92, 0.56), paint_mat, bevel=0.14)
    chassis.parent = root
    sub = chassis.modifiers.new('Subsurf', 'SUBSURF')
    sub.levels = 2
    sub.render_levels = 2

    # Low aerodynamic nose & sidepods
    nose = add_box(f'{name}_Nose', (1.75, 0.0, 0.36), (1.35, 1.65, 0.34), paint_mat, bevel=0.10)
    nose.parent = root
    splitter = add_box(f'{name}_Splitter', (2.25, 0.0, 0.19), (0.42, 1.96, 0.05), mat_carbon, bevel=0.015)
    splitter.parent = root

    # Sleek transparent wrap-around windshield (shows driver clearly!)
    shield = add_box(f'{name}_Windshield', (0.72, 0.0, 0.86), (0.68, 1.36, 0.36), mat_windshield, rot=(0, math.radians(-32), 0), bevel=0.06)
    shield.parent = root

    # Roll hoops behind driver + carbon GT rear wing
    roll = add_box(f'{name}_RollBar', (-0.78, 0.0, 0.96), (0.28, 1.24, 0.34), mat_carbon, bevel=0.06)
    roll.parent = root
    wing = add_box(f'{name}_RearWing', (-2.05, 0.0, 1.12), (0.38, 1.94, 0.06), mat_carbon, bevel=0.015)
    wing.parent = root
    for wy in (-0.56, 0.56):
        strut = add_box(f'{name}_WingStrut', (-2.02, wy, 0.88), (0.18, 0.05, 0.42), mat_carbon, bevel=0.01)
        strut.parent = root

    # Bright LED Headlights & Taillights
    for hy in (-0.64, 0.64):
        hl = add_box(f'{name}_HL', (2.22, hy, 0.50), (0.10, 0.34, 0.12), mat_headlight, bevel=0.03)
        hl.parent = root
        tl = add_box(f'{name}_TL', (-2.22, hy, 0.56), (0.10, 0.42, 0.11), mat_taillight, bevel=0.03)
        tl.parent = root

    # 4 Spinning Racing Wheels (stored for rotation keyframes!)
    wheels = []
    for wx in (-1.35, 1.38):
        for wy in (-0.98, 0.98):
            w_empty = bpy.data.objects.new(f'{name}_WheelPivot', None)
            scene.collection.objects.link(w_empty)
            w_empty.location = (wx, wy, 0.36)
            w_empty.parent = root

            bpy.ops.mesh.primitive_torus_add(major_radius=0.28, minor_radius=0.10, major_segments=28, minor_segments=14, rotation=(math.pi / 2, 0, 0))
            tire = bpy.context.active_object
            bpy.ops.object.shade_smooth()
            tire.data.materials.append(mat_rubber)
            tire.parent = w_empty

            bpy.ops.mesh.primitive_cylinder_add(radius=0.21, depth=0.18, vertices=16, rotation=(math.pi / 2, 0, 0))
            rim = bpy.context.active_object
            bpy.ops.object.shade_smooth()
            rim.data.materials.append(mat_alloy)
            rim.parent = w_empty
            wheels.append(w_empty)

    # Visible Driver Inside Cockpit (Woman in Red Car / Man in Blue Car)
    suit_mat = mat_woman_accent if is_woman_driver else mat_blue_car
    helm_mat = mat_woman_helmet if is_woman_driver else mat_man_helmet
    trim_mat = mat_woman_accent if is_woman_driver else mat_man_accent

    # Shoulders & Torso
    torso = add_box(f'{name}_DriverTorso', (-0.15, 0.0, 0.80), (0.34, 0.46 if is_woman_driver else 0.56, 0.44), suit_mat, bevel=0.08)
    torso.parent = root

    # Racing Helmet + Tinted Visor
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19 if is_woman_driver else 0.20, segments=20, ring_count=14, location=(-0.12, 0.0, 1.15))
    helmet = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    helmet.data.materials.append(helm_mat)
    helmet.parent = root

    visor = add_box(f'{name}_Visor', (0.04, 0.0, 1.16), (0.14, 0.28, 0.11), mat_visor, bevel=0.03)
    visor.parent = helmet.parent
    stripe = add_box(f'{name}_HelmStripe', (-0.12, 0.0, 1.32), (0.28, 0.06, 0.05), trim_mat, bevel=0.02)
    stripe.parent = root

    # Flowing dark ponytail trailing from woman driver's helmet!
    if is_woman_driver:
        for pi in range(3):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085 - pi * 0.015, segments=12, ring_count=10, location=(-0.34 - pi * 0.11, 0.0, 1.12 - pi * 0.03))
            p_seg = bpy.context.active_object
            bpy.ops.object.shade_smooth()
            p_seg.data.materials.append(mat_woman_hair)
            p_seg.parent = root

    # Steering wheel + driver arms gripping wheel
    bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.022, location=(0.35, 0.0, 0.88), rotation=(0, math.radians(72), 0))
    sw = bpy.context.active_object
    sw.data.materials.append(mat_carbon)
    sw.parent = root

    for ay in (-0.22, 0.22):
        arm = add_box(f'{name}_Arm', (0.10, ay, 0.85), (0.42, 0.10, 0.10), suit_mat, rot=(0, 0, -ay * 0.6), bevel=0.03)
        arm.parent = root

    return root, wheels


red_car, red_wheels = build_racer('RedCar_Woman', mat_red_car, is_woman_driver=True)
blue_car, blue_wheels = build_racer('BlueCar_Man', mat_blue_car, is_woman_driver=False)

# --- ANIMATE NECK-AND-NECK RACE -> EXACT SIMULTANEOUS PHOTO-FINISH TIE AT FRAME 230! ---
# Red Car (Left Lane y = +2.65) vs Blue Car (Right Lane y = -2.65)
red_keys = [
    (1, -46.0, 2.65),
    (75, -6.0, 2.55),     # Woman surges slightly ahead!
    (140, 27.5, 2.60),    # Man pulls ahead briefly!
    (195, 55.2, 2.65),    # Neck-and-neck sprint!
    (230, FINISH_X, 2.65),# EXACT SIMULTANEOUS FINISH LINE TIE!
    (300, 102.0, 2.65),   # Victory coast-down
]
blue_keys = [
    (1, -46.4, -2.65),
    (75, -7.2, -2.60),    # Slightly behind Red
    (140, 29.0, -2.55),   # Blue surges ahead!
    (195, 55.5, -2.65),   # Dead even!
    (230, FINISH_X, -2.65),# EXACT SIMULTANEOUS FINISH LINE TIE!
    (300, 102.0, -2.65),  # Victory coast-down
]

for f, x, y in red_keys:
    red_car.location = (x, y, 0.0)
    red_car.keyframe_insert(data_path='location', frame=f)
for f, x, y in blue_keys:
    blue_car.location = (x, y, 0.0)
    blue_car.keyframe_insert(data_path='location', frame=f)

# Spin all wheels rapidly throughout race
for w in red_wheels + blue_wheels:
    w.rotation_euler = (0, 0, 0)
    w.keyframe_insert(data_path='rotation_euler', index=1, frame=1)
    w.rotation_euler = (0, 180.0, 0)
    w.keyframe_insert(data_path='rotation_euler', index=1, frame=300)


# --- STEP 4: CELEBRATORY GOLDEN CONFETTI / SPARKS AT FINISH LINE (Frames 228-300) ---
confetti_grp = bpy.data.objects.new('FinishConfetti', None)
scene.collection.objects.link(confetti_grp)
for ci in range(45):
    bpy.ops.mesh.primitive_cube_add(
        size=0.14,
        location=(FINISH_X + random.uniform(-4, 6), random.uniform(-6.5, 6.5), random.uniform(2.5, 7.2)),
        rotation=(random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3))
    )
    cf = bpy.context.active_object
    cf.scale = (1.4, 0.8, 0.15)
    cf.data.materials.append(mat_gold_spark if ci % 2 == 0 else mat_finish_glow)
    cf.parent = confetti_grp

confetti_grp.scale = (0.001, 0.001, 0.001)
confetti_grp.keyframe_insert(data_path='scale', frame=225)
confetti_grp.scale = (1.0, 1.0, 1.0)
confetti_grp.keyframe_insert(data_path='scale', frame=234)
confetti_grp.location = (0, 0, 0)
confetti_grp.keyframe_insert(data_path='location', frame=230)
confetti_grp.location = (4.0, 0, -2.8)
confetti_grp.keyframe_insert(data_path='location', frame=300)


# --- STEP 5: DRAMATIC STADIUM FLOODLIGHT TOWERS ---
for fx in (-25, 15, 55, 78, 100):
    for side in (-1, 1):
        # Floodlight mast + glowing lamp bank
        add_box(f'Mast_{fx}_{side}', (fx, side * 16.5, 8.0), (0.45, 0.45, 16.0), mat_steel, bevel=0.02)
        add_box(f'LampBank_{fx}_{side}', (fx, side * 15.6, 15.4), (3.2, 0.45, 1.1), mat_flood_bulb, bevel=0.02)

        ldata = bpy.data.lights.new(f'StadiumLight_{fx}_{side}', type='AREA')
        ldata.energy = 14000.0 if abs(fx - FINISH_X) < 25 else 9000.0
        ldata.color = (0.95, 0.97, 1.0) if fx != 78 else (1.0, 0.90, 0.68)
        ldata.size = 4.0
        lobj = bpy.data.objects.new(f'StadiumLight_{fx}_{side}', ldata)
        scene.collection.objects.link(lobj)
        lobj.location = (fx, side * 14.5, 14.8)
        lobj.rotation_euler = (math.radians(side * 42), 0, 0)


# --- STEP 6: CINEMATIC 3-BEAT TRACKING CAMERA + SHALLOW DOF ---
cam_target = bpy.data.objects.new('CamTarget', None)
scene.collection.objects.link(cam_target)
for f, x, y, z in [
    (1, -46.0, 0.0, 0.9),
    (110, 12.0, 0.0, 0.95),
    (215, 65.0, 0.0, 0.95),
    (230, FINISH_X, 0.0, 1.1),
    (300, 88.0, 0.0, 2.2),
]:
    cam_target.location = (x, y, z)
    cam_target.keyframe_insert(data_path='location', frame=f)

cam_data = bpy.data.cameras.new('RaceCam')
cam_data.lens = 34.0
cam_data.dof.use_dof = True
cam_data.dof.focus_object = cam_target
cam_data.dof.aperture_fstop = 2.8

cam_obj = bpy.data.objects.new('RaceCam', cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

track_c = cam_obj.constraints.new(type='TRACK_TO')
track_c.target = cam_target
track_c.track_axis = 'TRACK_NEGATIVE_Z'
track_c.up_axis = 'UP_Y'

# Beat 1 (1-110): Low heroic front-3/4 tracking ahead of both cars
# Beat 2 (111-215): Tight side-profile nose-to-nose sprint showing both drivers
# Beat 3 (216-300): Sweep high over the checkered finish line & cheering stadium grandstands!
cam_keys = [
    (1, -35.0, 3.8, 1.65),
    (110, 22.5, 3.2, 1.55),
    (165, 42.0, 8.8, 2.05),
    (215, 68.5, 7.2, 2.20),
    (235, 81.5, 5.2, 3.60),
    (300, 108.0, 11.5, 7.80),
]
for f, cx, cy, cz in cam_keys:
    cam_obj.location = (cx, cy, cz)
    cam_obj.keyframe_insert(data_path='location', frame=f)

# Render all 300 frames on T4 GPU
bpy.ops.render.render(animation=True)
print('STADIUM_RACE_RENDER_COMPLETE')
