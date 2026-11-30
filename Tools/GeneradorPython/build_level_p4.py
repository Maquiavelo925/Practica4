"""Monta el nivel L_Practica4_VR: sala de baloncesto cerrada con la canasta del alumno.

Ejes: el jugador empieza en (250, 0) mirando a +X, hacia la canasta (poste en x=640).
  - Mesa A (balones) a su derecha, junto al punto de inicio.
  - Zona de triple (pad naranja) en x≈74, con la mesa B al lado.
  - Salida en la pared izquierda (y = -450), cerrada hasta llegar a la meta.
"""
import math
import os
import traceback

import unreal

TOOLS = os.path.dirname(os.path.abspath(__file__))
LOG = []


def log(*a):
    LOG.append(' '.join(str(x) for x in a))


EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
MAP = '/Game/Practica4/L_Practica4_VR'
BP = '/Game/Practica4/Blueprints/'
MAT = '/Game/Practica4/Materiales/'
CUBE = unreal.load_asset('/Engine/BasicShapes/Cube')
CYL = unreal.load_asset('/Engine/BasicShapes/Cylinder')

ROOM_X = (-400.0, 700.0)
ROOM_Y = (-450.0, 450.0)
ROOM_H = 460.0
HOOP_X = 640.0
RIM = (HOOP_X - 46.1, 0.0, 337.7)
R3 = 450.0
BALL_R = 10.17


def mat(n):
    return unreal.load_asset(MAT + n)


def cls(n):
    return unreal.load_class(None, f'{BP}{n}.{n}_C')


def folder(a, f):
    try:
        a.set_folder_path(f)
    except Exception:
        pass


def sm_actor(mesh, loc, rot=None):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), rot or unreal.Rotator(0, 0, 0))
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    a.static_mesh_component.set_static_mesh(mesh)
    return a


def box(label, center, size, material, fold, collide=True, yaw=0.0):
    """Caja (cubo de 100 cm centrado) en `center` con tamaño `size` en cm."""
    a = sm_actor(CUBE, center, unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(unreal.Vector(size[0] / 100, size[1] / 100, size[2] / 100))
    a.set_actor_label(label)
    a.static_mesh_component.set_material(0, mat(material))
    if not collide:
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    folder(a, fold)
    return a


def light(label, loc, color, intensity, radius, fold='Entorno/Luces', shadows=False):
    """Luz puntual; `intensity` en lúmenes."""
    a = EAS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
    a.set_actor_label(label)
    lc = a.point_light_component
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    try:
        lc.set_editor_property('intensity_units', unreal.LightUnits.LUMENS)
    except Exception as e:  # noqa
        log('units', e)
    lc.set_intensity(intensity)
    lc.set_light_color(unreal.LinearColor(*color))
    lc.set_attenuation_radius(radius)
    lc.set_cast_shadows(shadows)
    folder(a, fold)
    return a


def sign(label, text, loc, yaw, size, color, fold='Entorno/Rotulos'):
    a = EAS.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(label)
    t = a.text_render
    t.set_text(text)
    t.set_world_size(size)
    t.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    t.set_vertical_alignment(unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
    t.set_text_render_color(unreal.Color(*color))
    folder(a, fold)
    return a


def spawn(n, loc, yaw=0.0, label=None, fold=None):
    a = EAS.spawn_actor_from_class(cls(n), unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    if label:
        a.set_actor_label(label)
    if fold:
        folder(a, fold)
    return a


def setp(actor, name, value):
    try:
        actor.set_editor_property(name, value)
    except Exception as e:  # noqa
        log('SETP FAIL', actor.get_actor_label(), name, e)


def comp(actor, name):
    for c in actor.get_components_by_class(unreal.SceneComponent):
        if c.get_name() == name:
            return c
    raise RuntimeError(f'{actor.get_actor_label()} no tiene {name}')


# ---------------------------------------------------------------- nivel


def open_level():
    if unreal.EditorAssetLibrary.does_asset_exist(MAP):
        unreal.EditorLoadingAndSavingUtils.load_map(MAP)
        for a in EAS.get_all_level_actors():
            if not isinstance(a, (unreal.WorldSettings,)):
                try:
                    EAS.destroy_actor(a)
                except Exception:
                    pass
    else:
        LES.new_level(MAP)
    log('nivel abierto')


def room():
    F = 'Entorno/Sala'
    x0, x1 = ROOM_X
    y0, y1 = ROOM_Y
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = x1 - x0, y1 - y0
    box('Suelo', (cx, cy, -10), (w, d, 20), 'MI_Parquet', F)
    box('Techo', (cx, cy, ROOM_H + 10), (w, d, 20), 'MI_Techo', F)
    box('Pared_Fondo', (x1 + 10, cy, ROOM_H / 2), (20, d, ROOM_H), 'MI_Pared', F)
    box('Pared_Atras', (x0 - 10, cy, ROOM_H / 2), (20, d, ROOM_H), 'MI_Pared', F)
    box('Pared_Der', (cx, y1 + 10, ROOM_H / 2), (w, 20, ROOM_H), 'MI_Pared', F)
    box('Pared_Izq', (cx, y0 - 10, ROOM_H / 2), (w, 20, ROOM_H), 'MI_Pared', F)
    # Zócalo de neón (ayuda a leer el tamaño de la sala)
    N = 'Entorno/Neon'
    box('Neon_Fondo', (x1 - 1, cy, 6), (2, d, 4), 'MI_Neon_Cian', N, collide=False)
    box('Neon_Atras', (x0 + 1, cy, 6), (2, d, 4), 'MI_Neon_Cian', N, collide=False)
    box('Neon_Der', (cx, y1 - 1, 6), (w, 2, 4), 'MI_Neon_Cian', N, collide=False)
    box('Neon_Izq', (cx, y0 + 1, 6), (w, 2, 4), 'MI_Neon_Cian', N, collide=False)

    # Líneas de la pista: línea de tiros libres y arco de triple
    L = 'Pista/Lineas'
    ft_x = RIM[0] - 340
    box('Linea_TiroLibre', (ft_x, 0, 0.3), (4, 180, 0.6), 'MI_Neon_Blanco', L, collide=False)
    seg = 24
    for i in range(seg + 1):
        th = math.radians(-78 + 156 * i / seg)
        x = RIM[0] - R3 * math.cos(th)
        y = R3 * math.sin(th)
        if not (y0 + 10 < y < y1 - 10):
            continue
        box(f'Linea_Triple_{i:02d}', (x, y, 0.3), (5, 2 * math.pi * R3 * 156 / 360 / seg + 2, 0.6), 'MI_Neon_Naranja', L,
            collide=False, yaw=-math.degrees(th))
    # Luces
    for i, (lx, ly) in enumerate([(-150, -220), (-150, 220), (300, -220), (300, 220)]):
        light(f'Luz_Techo_{i}', (lx, ly, ROOM_H - 30), (1.0, 0.95, 0.88), 6000, 1100)
    light('Luz_Canasta', (RIM[0] - 80, 0, 430), (1.0, 0.97, 0.9), 8000, 700, shadows=True)
    light('Luz_Salida', (250, -380, 300), (0.6, 1.0, 0.7), 2000, 500)
    # Exposición acotada: sin esto la autoexposición quema la sala cerrada
    ppv = EAS.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 200), unreal.Rotator(0, 0, 0))
    ppv.set_actor_label('PostProceso')
    ppv.set_editor_property('unbound', True)
    st = ppv.get_editor_property('settings')
    for k, v in [('override_auto_exposure_min_brightness', True), ('auto_exposure_min_brightness', 4.0),
                 ('override_auto_exposure_max_brightness', True), ('auto_exposure_max_brightness', 7.0),
                 ('override_bloom_intensity', True), ('bloom_intensity', 0.35),
                 ('override_vignette_intensity', True), ('vignette_intensity', 0.0)]:
        try:
            st.set_editor_property(k, v)
        except Exception as e:  # noqa
            log('ppv', k, e)
    ppv.set_editor_property('settings', st)
    folder(ppv, 'Entorno/Luces')
    sky = EAS.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 300), unreal.Rotator(0, 0, 0))
    sky.set_actor_label('Luz_Ambiente')
    try:
        sc = sky.get_component_by_class(unreal.SkyLightComponent)
        sc.set_mobility(unreal.ComponentMobility.MOVABLE)
        sc.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
        sc.set_editor_property('cubemap', unreal.load_asset('/Engine/MapTemplates/Sky/SunsetAmbientCubemap'))
        sc.set_intensity(0.6)
    except Exception as e:  # noqa
        log('skylight', e)
    folder(sky, 'Entorno/Luces')
    log('sala OK')


def gameplay():
    # Jugador
    ps = EAS.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(250, 0, 2), unreal.Rotator(0, 0, 0))
    ps.set_actor_label('Inicio_Jugador')
    # Navegación para el teletransporte (generación en tiempo de ejecución)
    nav = EAS.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector((ROOM_X[0] + ROOM_X[1]) / 2, 0, 100), unreal.Rotator(0, 0, 0))
    nav.set_actor_label('Nav_Sala')
    nav.set_actor_scale3d(unreal.Vector((ROOM_X[1] - ROOM_X[0]) / 200, (ROOM_Y[1] - ROOM_Y[0]) / 200, 2.0))
    folder(nav, 'Sistema')

    G = 'Juego'
    canasta = spawn('BP_Canasta', (HOOP_X, 0, 0), 0, 'Canasta', G)
    # Panel de puntuación (director) en la pared del fondo, a la izquierda de la canasta
    director = spawn('BP_Director', (ROOM_X[1] - 8, -230, 250), 180, 'Director_Tutorial', G)

    # Mesas con huecos para 3 balones (A: inicio, B: zona de triple)
    def rack(label, cx, cy):
        top = 85.0
        box(f'{label}_Tablero', (cx, cy, top - 2.5), (45, 110, 5), 'MI_Mesa', G + '/Mesas')
        box(f'{label}_Pata', (cx, cy, (top - 5) / 2), (20, 20, top - 5), 'MI_Metal', G + '/Mesas')
        box(f'{label}_Base', (cx, cy, 2), (50, 50, 4), 'MI_Metal', G + '/Mesas')
        for sy in (-1, 1):
            box(f'{label}_BordeY{sy}', (cx, cy + sy * 54, top + 3), (45, 3, 6), 'MI_Neon_Cian', G + '/Mesas')
        for sx in (-1, 1):
            box(f'{label}_BordeX{sx}', (cx + sx * 21, cy, top + 3), (3, 110, 6), 'MI_Neon_Cian', G + '/Mesas')
        for k, sy in enumerate((-33, 0, 33)):
            box(f'{label}_Separador{k}', (cx, cy + sy + 16.5, top + 1.5), (40, 2, 3), 'MI_Metal', G + '/Mesas')
        return [unreal.Vector(cx, cy + sy, top + BALL_R + 0.5) for sy in (-33, 0, 33)]

    slots_a = rack('MesaA', 255, 85)
    zx = RIM[0] - 520
    slots_b = rack('MesaB', zx, 90)
    zona = spawn('BP_ZonaTriple', (zx, 0, 0), 0, 'Zona_Triple', G)
    balones = [spawn('BP_Balon', (p.x, p.y, p.z), 0, f'Balon{i + 1}', G + '/Balones') for i, p in enumerate(slots_a)]
    for b in balones:
        setp(b, 'Director', director)

    reloj = spawn('BP_Reloj', (250, 0, 120), 0, 'Reloj_Tiempo', G)
    setp(reloj, 'Director', director)
    icono_d = spawn('BP_Icono', (250, 30, 120), 0, 'Icono_ManoDerecha', G)
    setp(icono_d, 'Fuente', 'MotionControllerRightGrip')
    setp(icono_d, 'FuenteOtra', 'MotionControllerLeftGrip')
    icono_i = spawn('BP_Icono', (250, -30, 120), 0, 'Icono_ManoIzquierda', G)
    # El icono izquierdo va sobre el reloj (misma referencia: la malla de la mano izquierda)
    setp(icono_i, 'Fuente', 'HandLeft')
    setp(icono_i, 'FuenteOtra', 'MotionControllerRightGrip')
    setp(icono_i, 'OffsetPos', unreal.Vector(0.0, -2.5, 6.0))

    salida = spawn('BP_Salida', (250, ROOM_Y[0] + 5, 0), 90, 'Salida', G)

    setp(director, 'Balones', balones)
    setp(director, 'Reloj', reloj)
    setp(director, 'Canasta', canasta)
    setp(director, 'Zona3', zona)
    setp(director, 'Salida', salida)
    setp(director, 'IconoDer', icono_d)
    setp(director, 'IconoIzq', icono_i)
    setp(director, 'RackA', slots_a)
    setp(director, 'RackB', slots_b)
    setp(director, 'Radio3', R3)
    setp(canasta, 'Director', director)
    log('juego OK', 'aro', RIM, 'zona triple x', zx)


def main():
    try:
        open_level()
        room()
        gameplay()
        unreal.EditorLoadingAndSavingUtils.save_current_level()
        log('nivel guardado')
    except Exception:
        log('FATAL', traceback.format_exc())
    # Controles de la plantilla para la tabla del README
    try:
        imc = unreal.load_asset('/Game/XRFramework/Input/IMC_Default')
        maps = None
        for prop in ('mappings', 'default_key_mappings'):
            try:
                maps = imc.get_editor_property(prop)
                break
            except Exception:
                continue
        if maps is not None and not isinstance(maps, (list, tuple, unreal.Array)):
            try:
                maps = maps.get_editor_property('mappings')
            except Exception:
                pass
        for m in maps or []:
            log('IMC', m.get_editor_property('action').get_name(), m.get_editor_property('key'))
    except Exception:
        log('IMC FAIL', traceback.format_exc())
    open(os.path.join(TOOLS, 'build_level_p4.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))


main()
