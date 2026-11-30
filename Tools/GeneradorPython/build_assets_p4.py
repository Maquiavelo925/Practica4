"""Genera los assets de la Práctica 4: "Canasta del Tiempo".

Materiales, sonidos, panel UMG y Blueprints (balón, canasta, reloj, iconos, zona de triple,
salida y director del tutorial con el sistema de rebobinado de 15 s).

Ejecutar con:
  UnrealEditor-Cmd.exe Practica4.uproject -run=pythonscript -script=build_assets_p4.py -culture=en -NullRHI
"""
import json
import os
import sys
import traceback

import unreal

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import p4dsl  # noqa: E402
from p4dsl import BT  # noqa: E402
from editor_toolset.toolsets.blueprint import ContainerType  # noqa: E402

LOG = []


def log(*a):
    LOG.append(' '.join(str(x) for x in a))
    unreal.log(' '.join(str(x) for x in a))


ROOT = '/Game/Practica4'
BPDIR = ROOT + '/Blueprints'
UIDIR = ROOT + '/UI'
MATDIR = ROOT + '/Materiales'
SNDDIR = ROOT + '/Sonidos'
MODDIR = ROOT + '/Modelos'
FISDIR = ROOT + '/Fisica'

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
SUB = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
MEL = unreal.MaterialEditingLibrary

GRAB_CLASS = unreal.load_asset('/Game/XRFramework/Blueprints/BP_GrabComponent').generated_class()
CUBE = '/Engine/BasicShapes/Cube'
CYL = '/Engine/BasicShapes/Cylinder'
SPHERE = '/Engine/BasicShapes/Sphere'
HAPTIC = '/Game/XRFramework/Haptics/GrabHapticEffect.GrabHapticEffect'
MC_CLASS = '/Script/HeadMountedDisplay.MotionControllerComponent'

# Centro de la pelota en el FBX (el pivote del modelo está en el origen de la escena de Blender)
BALL_CENTER = unreal.Vector(-46.911, 0.0, 359.801)
BALL_RADIUS = 10.17
# Aro de la canasta, en coordenadas locales de la malla
RIM_LOCAL = unreal.Vector(-46.1, 0.0, 337.7)
WATCH_SCALE = 3.2   # las correas del modelo (1,4 de alto) tienen que abrazar la muñeca (~4,5 cm)
WATCH_Z0 = 92.59   # base inferior del reloj en el FBX


def snd(name):
    return f'{SNDDIR}/{name}.{name}'


# ---------------------------------------------------------------- utilidades (como en la P3)


def fresh(path):
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)


def limpiar_pc():
    """Borra la versión PC y los niveles de prueba (dependen de los Blueprints) en orden de dependencias."""
    for p in ('/Game/P4Tmp/L_PruebaPC', '/Game/P4Tmp/BP_PruebaPC', '/Game/P4Tmp/L_Prueba', '/Game/P4Tmp/BP_Prueba',
              ROOT + '/L_Practica4_PC', BPDIR + '/BP_ModoPC', BPDIR + '/BP_PawnPC'):
        fresh(p)


def cls_path(name, folder=BPDIR):
    return f'{folder}/{name}.{name}_C'


def new_bp(name, parent):
    fresh(f'{BPDIR}/{name}')
    bp = BT.create(BPDIR, name, parent.static_class() if hasattr(parent, 'static_class') else parent)
    p4dsl.CLASSES[name] = cls_path(name)
    return bp


def handles(bp):
    return SUB.k2_gather_subobject_data_for_blueprint(bp)


def root_handle(bp):
    return handles(bp)[0]


def comp_obj(h):
    data = SUB.k2_find_subobject_data_from_handle(h)
    return unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)


def add_comp(bp, name, cls, parent=None, props=None):
    parent = parent or root_handle(bp)
    h, fail = SUB.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=bp))
    if str(fail):
        log('ADD COMP FAIL', bp.get_name(), name, fail)
    SUB.rename_subobject(h, name)
    obj = comp_obj(h)
    for k, v in (props or {}).items():
        try:
            obj.set_editor_property(k, v)
        except Exception as e:  # noqa
            log('PROP FAIL', bp.get_name(), name, k, e)
    return h, obj


def mesh_comp(bp, name, mesh, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=None, mat=None, collide=False):
    props = {'static_mesh': unreal.load_asset(mesh), 'relative_location': unreal.Vector(*loc),
             'relative_scale3d': unreal.Vector(*scale)}
    if rot is not None:
        props['relative_rotation'] = rot
    h, o = add_comp(bp, name, unreal.StaticMeshComponent, parent, props)
    if mat:
        o.set_material(0, unreal.load_asset(f'{MATDIR}/{mat}'))
    if not collide:
        o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        try:
            o.set_editor_property('can_character_step_up_on', unreal.CanBeCharacterBase.ECB_NO)
        except Exception:
            pass
    return h, o


def text_comp(bp, name, text, size, color, parent=None, loc=(0, 0, 0), rot=None, hidden=False):
    props = {'text': text, 'world_size': size,
             'horizontal_alignment': unreal.HorizTextAligment.EHTA_CENTER,
             'vertical_alignment': unreal.VerticalTextAligment.EVRTA_TEXT_CENTER,
             'text_render_color': unreal.Color(*color),
             'relative_location': unreal.Vector(*loc)}
    if rot is not None:
        props['relative_rotation'] = rot
    h, o = add_comp(bp, name, unreal.TextRenderComponent, parent, props)
    if hidden:
        o.set_editor_property('hidden_in_game', True)
    return h, o


def physics(obj, simulate=True, mass=0.0, ccd=False, notify=False, profile='PhysicsActor', physmat=None):
    bi = obj.get_editor_property('body_instance')
    for k, v in [('simulate_physics', simulate), ('use_ccd', ccd), ('notify_rigid_body_collision', notify)]:
        try:
            bi.set_editor_property(k, v)
        except Exception as e:  # noqa
            log('BI FAIL', k, e)
    if mass > 0:
        for k, v in [('override_mass', True), ('mass_in_kg_override', mass)]:
            try:
                bi.set_editor_property(k, v)
            except Exception as e:  # noqa
                log('BI FAIL', k, e)
    try:
        bi.set_editor_property('collision_profile_name', profile)
    except Exception as e:  # noqa
        log('BI FAIL profile', e)
    if physmat is not None:
        try:
            bi.set_editor_property('phys_material_override', physmat)
        except Exception as e:  # noqa
            log('BI FAIL physmat', e)
    for k, v in [('linear_damping', 0.05), ('angular_damping', 0.3)]:
        try:
            bi.set_editor_property(k, v)
        except Exception:
            pass
    obj.set_editor_property('body_instance', bi)
    try:
        obj.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
    except Exception:
        pass


def var(bp, name, typ, editable=False, container=None):
    if container:
        BT.add_variable(bp, name, typ, None, container)
    else:
        BT.add_variable(bp, name, typ)
    if editable:
        unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, name, True)


def ovar(bp, name, cls, editable=False, array=False):
    c = cls if isinstance(cls, unreal.Class) else unreal.load_class(None, cls)
    if array:
        BT.add_object_variable(bp, name, c, None, ContainerType.ARRAY)
    else:
        BT.add_object_variable(bp, name, c)
    if editable:
        unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, name, True)


def fn(bp, name, inputs=(), outputs=()):
    g = BT.add_function_graph(bp, name)
    for pname, ptype in inputs:
        if isinstance(ptype, str) and ptype.startswith('/'):
            BT.add_object_function_param(g, pname, unreal.load_class(None, ptype), True)
        else:
            BT.add_function_param(g, pname, ptype, True)
    for pname, ptype in outputs:
        if isinstance(ptype, str) and ptype.startswith('/'):
            BT.add_object_function_param(g, pname, unreal.load_class(None, ptype), False)
        else:
            BT.add_function_param(g, pname, ptype, False)
    return g


def graph(bp, name):
    return BT.get_graph(bp, name)


def compile_bp(bp):
    try:
        BT.compile_blueprint(bp)
    except Exception as e:  # noqa
        log('COMPILE EXC', bp.get_name(), e)


def set_cdo(bp, values):
    compile_bp(bp)
    cdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
    for k, v in values.items():
        try:
            cdo.set_editor_property(k, v)
        except Exception as e:  # noqa
            log('CDO FAIL', bp.get_name(), k, e)


def make_root(bp, h):
    if not SUB.make_new_scene_root(handles(bp)[0], h, bp):
        log('ROOT FAIL', bp.get_name())


# ---------------------------------------------------------------- materiales


def make_material(name, unlit=False, translucent=False, emissive_mult=1.0, opacity=1.0, pulse=False):
    path = f'{MATDIR}/{name}'
    fresh(path)
    m = AT.create_asset(name, MATDIR, unreal.Material, unreal.MaterialFactoryNew())
    if unlit:
        m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    if translucent:
        m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 0)
    col.set_editor_property('parameter_name', 'Color')
    col.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    if unlit:
        mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
        mul.set_editor_property('const_b', emissive_mult)
        MEL.connect_material_expressions(col, '', mul, 'A')
        MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        MEL.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
        r = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 200)
        r.set_editor_property('parameter_name', 'Roughness')
        r.set_editor_property('default_value', 0.5)
        MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
        me = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 300)
        me.set_editor_property('parameter_name', 'Metallic')
        me.set_editor_property('default_value', 0.0)
        MEL.connect_material_property(me, '', unreal.MaterialProperty.MP_METALLIC)
    if translucent:
        if pulse:
            # Opacidad que late sola: 0.1 + 0.45 * (0.5 + 0.5 * sin(2*pi*t*1.3))
            t = MEL.create_material_expression(m, unreal.MaterialExpressionTime, -900, 400)
            sp = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -750, 400)
            sp.set_editor_property('const_b', 1.3)
            MEL.connect_material_expressions(t, '', sp, 'A')
            s = MEL.create_material_expression(m, unreal.MaterialExpressionSine, -600, 400)
            s.set_editor_property('period', 1.0)
            MEL.connect_material_expressions(sp, '', s, '')
            bs = MEL.create_material_expression(m, unreal.MaterialExpressionConstantBiasScale, -450, 400)
            bs.set_editor_property('bias', 1.0)
            bs.set_editor_property('scale', 0.5)
            MEL.connect_material_expressions(s, '', bs, '')
            k = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 400)
            k.set_editor_property('const_b', 0.45)
            MEL.connect_material_expressions(bs, '', k, 'A')
            add = MEL.create_material_expression(m, unreal.MaterialExpressionAdd, -150, 400)
            add.set_editor_property('const_b', 0.1)
            MEL.connect_material_expressions(k, '', add, 'A')
            MEL.connect_material_property(add, '', unreal.MaterialProperty.MP_OPACITY)
        else:
            o = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 300)
            o.set_editor_property('r', opacity)
            MEL.connect_material_property(o, '', unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def make_mi(name, parent, color, rough=None, metal=None):
    path = f'{MATDIR}/{name}'
    fresh(path)
    mi = AT.create_asset(name, MATDIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    MEL.set_material_instance_vector_parameter_value(mi, 'Color', unreal.LinearColor(*color))
    if rough is not None:
        MEL.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
    if metal is not None:
        MEL.set_material_instance_scalar_parameter_value(mi, 'Metallic', metal)
    EAL.save_loaded_asset(mi)
    return mi


def build_materials():
    base = make_material('M_P4_Color')
    neon = make_material('M_P4_Neon', unlit=True, emissive_mult=5.0)
    pulso = make_material('M_P4_Pulso', unlit=True, translucent=True, emissive_mult=3.0, pulse=True)
    mats = {
        'MI_Parquet': (base, (0.55, 0.3, 0.12, 1), 0.35, 0.0),
        'MI_Pared': (base, (0.11, 0.13, 0.2, 1), 0.85, 0.0),
        'MI_Techo': (base, (0.03, 0.03, 0.045, 1), 0.9, 0.0),
        'MI_Metal': (base, (0.55, 0.57, 0.6, 1), 0.25, 1.0),
        'MI_Mesa': (base, (0.08, 0.09, 0.12, 1), 0.6, 0.0),
        'MI_Puerta': (base, (0.2, 0.06, 0.05, 1), 0.6, 0.0),
    }
    for n, (p, c, r, me) in mats.items():
        make_mi(n, p, c, r, me)
    for n, c in {'MI_Neon_Cian': (0.1, 0.8, 1.0, 1), 'MI_Neon_Naranja': (1.0, 0.45, 0.05, 1),
                 'MI_Neon_Verde': (0.2, 1.0, 0.3, 1), 'MI_Neon_Rojo': (1.0, 0.08, 0.05, 1),
                 'MI_Neon_Blanco': (1.0, 1.0, 1.0, 1)}.items():
        make_mi(n, neon, c)
    for n, c in {'MI_Pulso_Verde': (0.2, 1.0, 0.35, 1), 'MI_Pulso_Amarillo': (1.0, 0.85, 0.1, 1),
                 'MI_Pulso_Cian': (0.15, 0.85, 1.0, 1), 'MI_Pulso_Naranja': (1.0, 0.45, 0.05, 1)}.items():
        make_mi(n, pulso, c)
    log('materiales OK')


# ---------------------------------------------------------------- modelos del alumno, física y sonidos


def setup_models():
    sml = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    can = unreal.load_asset(f'{MODDIR}/Canasta')
    bs = can.get_editor_property('body_setup')
    bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    can.set_editor_property('body_setup', bs)
    EAL.save_loaded_asset(can)
    for n in ('BaseReloj', 'BotonReloj', 'PelotaBaloncesto'):
        m = unreal.load_asset(f'{MODDIR}/{n}')
        try:
            sml.remove_collisions(m)
        except Exception:
            pass
        EAL.save_loaded_asset(m)
    fresh(f'{FISDIR}/PM_Balon')
    pm = AT.create_asset('PM_Balon', FISDIR, unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
    for k, v in [('restitution', 0.78), ('friction', 0.7), ('density', 0.1)]:
        try:
            pm.set_editor_property(k, v)
        except Exception as e:  # noqa
            log('PM', k, e)
    try:
        pm.set_editor_property('restitution_combine_mode', unreal.FrictionCombineMode.MAX)
        pm.set_editor_property('override_restitution_combine_mode', True)
    except Exception as e:  # noqa
        log('PM combine', e)
    EAL.save_loaded_asset(pm)
    log('modelos y fisica OK')


def import_sounds():
    wavdir = os.path.join(TOOLS, 'wav')
    tasks = []
    for f in sorted(os.listdir(wavdir)):
        if not f.endswith('.wav'):
            continue
        t = unreal.AssetImportTask()
        t.filename = os.path.join(wavdir, f)
        t.destination_path = SNDDIR
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    log('sonidos', sum(len(t.imported_object_paths) for t in tasks))


# ---------------------------------------------------------------- panel UMG


def umg(tool, **kw):
    r = unreal.ToolsetRegistry.execute_tool('UMGToolSet.UMGToolSet', tool, json.dumps(kw))
    if r.error:
        raise RuntimeError(f'UMG {tool}: {r.error}')
    v = r.value
    return json.loads(v) if isinstance(v, str) and v else v


def ref(obj_or_path):
    p = obj_or_path if isinstance(obj_or_path, str) else obj_or_path.get_path_name()
    return {'refPath': p}


def build_widget():
    fresh(f'{UIDIR}/WBP_Panel')
    umg('CreateWidgetBlueprint', folderPath=UIDIR, assetName='WBP_Panel', parentClass=ref('/Script/UMG.UserWidget'))
    wbp = unreal.load_asset(f'{UIDIR}/WBP_Panel')
    p4dsl.CLASSES['WBP_Panel'] = cls_path('WBP_Panel', UIDIR)

    def add(cls, name, parent=None):
        kw = dict(widgetBlueprint=ref(wbp), widgetClass=ref(cls), widgetDisplayName=name)
        if parent is not None:
            kw['parentWidget'] = ref(parent)
        res = umg('AddWidget', **kw)
        info = res.get('returnValue', res) if isinstance(res, dict) else res

        def path_of(x):
            if isinstance(x, dict):
                return x.get('refPath')
            return x or None
        w = unreal.load_object(None, path_of(info['widget']))
        sp = path_of(info.get('slot'))
        slot = unreal.load_object(None, sp) if sp else None
        return w, slot

    fondo, _ = add('/Script/UMG.Border', 'Fondo')
    fondo.set_editor_property('brush_color', unreal.LinearColor(0.01, 0.015, 0.04, 0.9))
    fondo.set_editor_property('padding', unreal.Margin(30, 18, 30, 18))
    ov, _ = add('/Script/UMG.Overlay', 'Capas', fondo)
    vb, vslot = add('/Script/UMG.VerticalBox', 'Columna', ov)
    try:
        vslot.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_FILL)
        vslot.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)
    except Exception as e:  # noqa
        log('slot', e)

    def text(name, parent, size, color, bold=True):
        t, s = add('/Script/UMG.TextBlock', name, parent)
        f = t.get_editor_property('font')
        f.set_editor_property('size', size)
        try:
            f.set_editor_property('typeface_font_name', 'Bold' if bold else 'Regular')
        except Exception:
            pass
        t.set_editor_property('font', f)
        t.set_editor_property('color_and_opacity', unreal.SlateColor(unreal.LinearColor(*color)))
        t.set_editor_property('justification', unreal.TextJustify.CENTER)
        t.set_editor_property('auto_wrap_text', True)
        if s is not None:
            try:
                s.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_FILL)
                s.set_editor_property('padding', unreal.Margin(0, 4, 0, 4))
            except Exception:
                pass
        umg('ToggleWidgetAsVariable', widgetBlueprint=ref(wbp), widget=ref(t), bIsVariable=True)
        return t, s

    t1, _ = text('TxtTitulo', vb, 30, (0.6, 0.9, 1, 1))
    t1.set_editor_property('text', 'CANASTA DEL TIEMPO')
    t2, _ = text('TxtPuntos', vb, 72, (1, 0.85, 0.2, 1))
    t2.set_editor_property('text', '0 / 10')
    t3, _ = text('TxtInfo', vb, 30, (1, 1, 1, 1))
    t3.set_editor_property('text', 'TIROS 5 / 5')
    # Línea de destello propia (reserva su hueco: no tapa la puntuación)
    t4, _ = text('TxtDestello', vb, 48, (0.4, 1, 0.5, 1))
    t4.set_editor_property('text', ' ')
    t4.set_editor_property('visibility', unreal.SlateVisibility.HIDDEN)
    t5, _ = text('TxtPista', vb, 22, (0.55, 1, 0.6, 1), bold=False)
    t5.set_editor_property('text', '')
    t4.set_editor_property('shadow_offset', unreal.Vector2D(4, 4))
    t4.set_editor_property('shadow_color_and_opacity', unreal.LinearColor(0, 0, 0, 0.95))
    umg('CompileWidgetBlueprint', widgetBlueprint=ref(wbp))

    g1 = fn(wbp, 'Actualizar', [('Puntos', 'text'), ('Info', 'text'), ('Pista', 'text')])
    g2 = fn(wbp, 'Destello', [('Texto', 'text')])
    g3 = fn(wbp, 'OcultarDestello')
    compile_bp(wbp)
    p4dsl.write(g1, '''
(fn Actualizar (Puntos Info Pista)
  (Widget|SetText(Text) :self (Get|TxtPuntos) :InText Puntos)
  (Widget|SetText(Text) :self (Get|TxtInfo) :InText Info)
  (Widget|SetText(Text) :self (Get|TxtPista) :InText Pista))''', 'WBP.Actualizar')
    p4dsl.write(g2, '''
(fn Destello (Texto)
  (Widget|SetText(Text) :self (Get|TxtDestello) :InText Texto)
  (Widget|SetVisibility :self (Get|TxtDestello) :InVisibility "HitTestInvisible")
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "OcultarDestello" :Time 1.8 :bLooping false))''', 'WBP.Destello')
    p4dsl.write(g3, '''
(fn OcultarDestello ()
  (Widget|SetVisibility :self (Get|TxtDestello) :InVisibility "Hidden"))''', 'WBP.Ocultar')
    p4dsl.compile_and_report(wbp)
    EAL.save_loaded_asset(wbp)
    log('widget OK')


# ---------------------------------------------------------------- DSL compartido

# Lanzamiento: igual que en la P3 (la velocidad se estima con la posición de la mano porque
# el GrabComponent desactiva la física al agarrar y la velocidad se perdería al soltar).
COMMON_GRAB = '''
(fn EnMano ()
  (return (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Transformation|GetAttachParent :self (Get|Esfera)))))
'''

COMMON_THROW = '''
(fn ActualizarLanzamiento (DT)
  (bind loc (Transformation|GetWorldLocation :self (Get|Esfera)))
  (bind held (Call|EnMano))
  (if held
    (if (> DT 0.0001)
      (Set|Vel (+ (* (/ (- loc (Get|PosAnt)) DT) 0.6) (* (Get|Vel) 0.4))))
    (if (not (Get|Agarrado))
      (Set|Agarrado true)
      (Call|AlAgarrar))
    (else
      (if (Get|Agarrado)
        (Set|Agarrado false)
        (Physics|SetSimulatePhysics :self (Get|Esfera) :bSimulate true)
        (Set|Vel (CallOf|BP_Director|VelocidadLanzamiento :self (Get|Director) :P loc :V (* (Get|Vel) (Get|Factor))))
        (Physics|SetPhysicsLinearVelocity :self (Get|Esfera) :NewVel (Get|Vel))
        (Call|AlSoltar))))
  (Set|PosAnt loc))
'''

# Busca en el pawn el componente cuyo nombre contiene `Fuente` (p. ej. "HandLeft", "MotionControllerRightGrip")
# y se engancha a él; `FuenteOtra` localiza la otra mano (para pulsar el reloj).
ATTACH_TO_HAND = '''
(fn IntentarPegar ()
  (bind pawn (Game|GetPlayerPawn :PlayerIndex 0))
  (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object pawn)
    (bind comps (Actor|GetComponentsByClass :self pawn :ComponentClass "/Script/Engine.SceneComponent"))
    (for c comps
      (bind sc (Utilities|Casting|CastToSceneComponent :Object c)
        (:then
          (bind nom (Utilities|GetObjectName :Object sc))
          (if (Utilities|String|Contains :SearchIn nom :Substring (Get|Fuente) :bUseCase false :bSearchFromEnd false)
            (Set|Mando sc))
          (if (Utilities|String|Contains :SearchIn nom :Substring (Get|FuenteOtra) :bUseCase false :bSearchFromEnd false)
            (Set|ManoOtra sc)))
        (:CastFailed)))
    (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|Mando))
      (Transformation|AttachActorToComponent :self self :Parent (Get|Mando) :LocationRule "SnapToTarget" :RotationRule "SnapToTarget" :ScaleRule "KeepWorld" :bWeldSimulatedBodies false)
      (Transformation|SetActorRelativeLocation :self self :NewRelativeLocation (Get|OffsetPos) :bSweep false :bTeleport true)
      (Transformation|SetActorRelativeRotation :self self :NewRelativeRotation (Get|OffsetRot) :bSweep false :bTeleport true)
      (Set|Pegado true))))
'''


def attach_vars(bp, fuente, otra, pos, rot):
    var(bp, 'Fuente', 'string', editable=True)
    var(bp, 'FuenteOtra', 'string', editable=True)
    var(bp, 'OffsetPos', 'Vector', editable=True)
    var(bp, 'OffsetRot', 'Rotator', editable=True)
    var(bp, 'Pegado', 'bool')
    ovar(bp, 'Mando', unreal.SceneComponent.static_class())
    ovar(bp, 'ManoOtra', unreal.SceneComponent.static_class())
    fn(bp, 'IntentarPegar')
    return {'Fuente': fuente, 'FuenteOtra': otra, 'OffsetPos': pos, 'OffsetRot': rot}


def haptic(hand, scale=1.0):
    return (f'(Game|Feedback|PlayHapticEffect :self (Game|GetPlayerController :PlayerIndex 0) '
            f':HapticEffect "{HAPTIC}" :Hand "{hand}" :Scale {scale} :bLoop false)')


def sound_at(name, where, vol=1.0):
    return f'(Audio|PlaySoundatLocation :Sound "{snd(name)}" :Location {where} :VolumeMultiplier {vol} :PitchMultiplier 1.0)'


def sound2d(name, vol=1.0):
    return f'(Audio|PlaySound2D :Sound "{snd(name)}" :VolumeMultiplier {vol} :PitchMultiplier 1.0)'


CAM = '(Camera|GetCameraLocation :self (Game|GetPlayerCameraManager :PlayerIndex 0))'
NOW = '(Utilities|Time|GetGameTimeinSeconds)'


def vec(x, y, z):
    f = lambda v: v if isinstance(v, str) else float(v)  # noqa: E731
    return f'(Math|Vector|MakeVector :X {f(x)} :Y {f(y)} :Z {f(z)})'


def cat(*parts):
    """Concatena cadenas con nodos Append explícitos ('+' con un literal delante no tipa bien)."""
    e = parts[0]
    for p in parts[1:]:
        e = f'(Utilities|String|Append :A {e} :B {p})'
    return e


def rotz(yaw_expr):
    return f'(Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw {yaw_expr})'


# ---------------------------------------------------------------- Blueprints


def build_blueprints():
    A = unreal.Actor
    names = ['BP_Director', 'BP_Balon', 'BP_Canasta', 'BP_Reloj', 'BP_Icono', 'BP_ZonaTriple', 'BP_Salida']
    B = {n: new_bp(n, A) for n in names}
    for b in B.values():
        compile_bp(b)
    pm = unreal.load_asset(f'{FISDIR}/PM_Balon')

    # ======================= componentes =======================
    # --- Balón: esfera física como raíz (rebota perfecto) y la malla del alumno centrada dentro
    bl = B['BP_Balon']
    hs, esfera = add_comp(bl, 'Esfera', unreal.SphereComponent, None, {'sphere_radius': BALL_RADIUS})
    physics(esfera, True, 0.6, ccd=True, notify=True, physmat=pm)
    make_root(bl, hs)
    hm, _ = mesh_comp(bl, 'Mesh', f'{MODDIR}/PelotaBaloncesto', hs,
                      loc=(-BALL_CENTER.x, -BALL_CENTER.y, -BALL_CENTER.z))
    add_comp(bl, 'Grab', GRAB_CLASS, hs)

    # --- Canasta del alumno (colisión compleja: el balón pasa por dentro del aro)
    ca = B['BP_Canasta']
    hc, cmesh = add_comp(ca, 'Mesh', unreal.StaticMeshComponent, None, {'static_mesh': unreal.load_asset(f'{MODDIR}/Canasta')})
    cmesh.set_collision_profile_name('BlockAll')
    make_root(ca, hc)

    # --- Reloj (modelos del alumno). Raíz = muñeca; +Z local sale del dorso de la muñeca.
    rl = B['BP_Reloj']
    s = WATCH_SCALE
    z0 = -WATCH_Z0 * s
    mesh_comp(rl, 'Base', f'{MODDIR}/BaseReloj', None, loc=(0, 0, z0), scale=(s, s, s))
    hp, _ = add_comp(rl, 'PivoteBoton', unreal.SceneComponent, None, {'relative_location': unreal.Vector(0, 0, 0)})
    mesh_comp(rl, 'Boton', f'{MODDIR}/BotonReloj', hp, loc=(0, 0, z0), scale=(s, s, s))
    # Marca en el borde del dial para que se vea girar al rebobinar
    top = (95.3 - WATCH_Z0) * s
    mesh_comp(rl, 'Marca', CUBE, hp, loc=(0, 0.6 * s, top - 0.1), scale=(0.006, 0.015, 0.004), mat='MI_Neon_Verde')
    add_comp(rl, 'Tecla', unreal.SceneComponent, hp, {'relative_location': unreal.Vector(0, 0, top)})
    text_comp(rl, 'Texto', 'PULSA!', 2.2, (90, 255, 120, 255), None, loc=(0, 0, top + 4.0), hidden=True)

    # --- Icono de ayuda sobre el mando
    ic = B['BP_Icono']
    hmk, _ = mesh_comp(ic, 'Marca', SPHERE, None, loc=(0, 0, 0), scale=(0.035, 0.035, 0.035), mat='MI_Neon_Cian')
    text_comp(ic, 'Texto', 'GRIP', 2.0, (80, 230, 255, 255), None, loc=(0, 0, 9.0))
    text_comp(ic, 'Flecha', 'v', 3.0, (80, 230, 255, 255), None, loc=(0, 0, 5.0))

    # --- Zona de triple (pad en el suelo)
    zt = B['BP_ZonaTriple']
    mesh_comp(zt, 'Pad', CYL, None, loc=(0, 0, 0.6), scale=(1.2, 1.2, 0.012), mat='MI_Neon_Naranja')
    text_comp(zt, 'Texto', '3 PTS', 18.0, (255, 140, 30, 255), None, loc=(0, 0, 25.0), rot=unreal.Rotator(roll=0, pitch=0, yaw=0))

    # --- Salida: marco + puerta que sube + pad (frente local +X)
    sa = B['BP_Salida']
    mesh_comp(sa, 'MarcoI', CUBE, None, loc=(0, -65, 120), scale=(0.2, 0.1, 2.4), mat='MI_Neon_Rojo', collide=True)
    mesh_comp(sa, 'MarcoD', CUBE, None, loc=(0, 65, 120), scale=(0.2, 0.1, 2.4), mat='MI_Neon_Rojo', collide=True)
    mesh_comp(sa, 'MarcoS', CUBE, None, loc=(0, 0, 245), scale=(0.2, 1.4, 0.1), mat='MI_Neon_Rojo', collide=True)
    mesh_comp(sa, 'Puerta', CUBE, None, loc=(0, 0, 115), scale=(0.08, 1.2, 2.3), mat='MI_Puerta', collide=True)
    mesh_comp(sa, 'Pad', CYL, None, loc=(75, 0, 0.6), scale=(1.0, 1.0, 0.012), mat='MI_Neon_Rojo')
    text_comp(sa, 'Texto', 'SALIDA', 22.0, (255, 60, 40, 255), None, loc=(12, 0, 280))

    # --- Director: panel de puntuación
    di = B['BP_Director']
    _, w = add_comp(di, 'Panel', unreal.WidgetComponent, None, {
        'widget_class': unreal.load_class(None, p4dsl.CLASSES['WBP_Panel']),
        'draw_size': unreal.IntPoint(900, 520),
        'relative_scale3d': unreal.Vector(0.25, 0.25, 0.25),
    })
    for f, a in [('set_widget_space', unreal.WidgetSpace.WORLD), ('set_two_sided', True),
                 ('set_collision_enabled', unreal.CollisionEnabled.NO_COLLISION)]:
        try:
            getattr(w, f)(a)
        except Exception as e:  # noqa
            log('widget comp', f, e)

    for b in B.values():
        compile_bp(b)

    # ======================= variables =======================
    D = cls_path('BP_Director')
    for n in ('BP_Balon', 'BP_Reloj', 'BP_Canasta'):
        ovar(B[n], 'Director', D, editable=True)
    MI = unreal.MaterialInterface.static_class()

    # Balón
    for v, t in [('Agarrado', 'bool'), ('PosAnt', 'Vector'), ('Vel', 'Vector'), ('EnVuelo', 'bool'), ('PosSoltada', 'Vector'),
                 ('ZAnt', 'float'), ('TVuelo', 'float'), ('TQuieto', 'float'), ('TBote', 'float'), ('Inicial', 'Transform')]:
        var(bl, v, t)
    var(bl, 'Factor', 'float', editable=True)
    ovar(bl, 'MatAyuda', MI, editable=True)

    # Canasta
    var(ca, 'OffsetAro', 'Vector', editable=True)
    var(ca, 'Ayuda', 'bool')
    ovar(ca, 'MatAyuda', MI, editable=True)
    ovar(ca, 'MatAcierto', MI, editable=True)

    # Reloj
    # Enganchado a la malla de la mano izquierda: en su espacio los dedos van hacia +Y y el dorso hacia +Z
    # (hueso wrist_outer_l en (0, 0, 2.24)), así que el reloj queda sobre el dorso de la muñeca.
    reloj_cdo = attach_vars(rl, 'HandLeft', 'MotionControllerRightGrip', unreal.Vector(0.0, 2.5, -1.3),
                            unreal.Rotator(roll=0, pitch=0, yaw=0))
    for v, t in [('TPulsado', 'float'), ('Girando', 'float'), ('Nivel', 'int')]:
        var(rl, v, t)
    var(rl, 'RadioPulsar', 'float', editable=True)
    ovar(rl, 'MatAyuda', MI, editable=True)

    # Icono
    icono_cdo = attach_vars(ic, 'MotionControllerRightGrip', 'MotionControllerLeftGrip', unreal.Vector(0, 0, 0),
                            unreal.Rotator(roll=0, pitch=0, yaw=0))
    var(ic, 'Visible', 'bool')

    # Zona triple
    ovar(zt, 'MatAyuda', MI, editable=True)

    # Salida
    for v, t in [('Abierta', 'bool'), ('Alfa', 'float')]:
        var(sa, v, t)
    var(sa, 'RadioPad', 'float', editable=True)
    ovar(sa, 'MatAbierta', MI, editable=True)

    # Director
    ovar(di, 'Balones', cls_path('BP_Balon'), editable=True, array=True)
    ovar(di, 'Reloj', cls_path('BP_Reloj'), editable=True)
    ovar(di, 'Canasta', cls_path('BP_Canasta'), editable=True)
    ovar(di, 'Zona3', cls_path('BP_ZonaTriple'), editable=True)
    ovar(di, 'Salida', cls_path('BP_Salida'), editable=True)
    ovar(di, 'IconoDer', cls_path('BP_Icono'), editable=True)
    ovar(di, 'IconoIzq', cls_path('BP_Icono'), editable=True)
    var(di, 'RackA', 'Vector', editable=True, container=ContainerType.ARRAY)
    var(di, 'RackB', 'Vector', editable=True, container=ContainerType.ARRAY)
    for v, t in [('SegundosRetroceso', 'float'), ('TirosMax', 'int'), ('Meta', 'int'), ('Radio3', 'float'),
                 ('Intervalo', 'float'), ('HistorialMax', 'int'), ('DuracionRebobinado', 'float'),
                 ('TAyuda1', 'float'), ('TAyuda2', 'float'), ('NivelSiguiente', 'name'),
                 ('SalaMin', 'Vector'), ('SalaMax', 'Vector'), ('RadioCabeza', 'float'), ('ForzarAsistido', 'bool')]:
        var(di, v, t, editable=True)
    for v, t in [('Aro', 'Vector'), ('Puntos', 'int'), ('Tiros', 'int'), ('Paso', 'int'), ('TPaso', 'float'), ('Ayuda', 'int'),
                 ('Rebobinando', 'bool'), ('RebT', 'float'), ('RebIni', 'float'), ('RebFin', 'float'), ('Completado', 'bool'),
                 ('Desbloqueado', 'bool'), ('EnPared', 'bool'), ('Pista', 'string'), ('N', 'int'), ('K', 'int'), ('Idx', 'int'), ('Desfase', 'float'),
                 ('PrevCam', 'Vector'), ('TienePrev', 'bool'), ('Asistido', 'bool')]:
        var(di, v, t)
    var(di, 'BufT', 'Transform', container=ContainerType.ARRAY)
    var(di, 'BufV', 'Vector', container=ContainerType.ARRAY)
    var(di, 'BufW', 'Vector', container=ContainerType.ARRAY)
    var(di, 'BufPuntos', 'int', container=ContainerType.ARRAY)
    var(di, 'BufTiros', 'int', container=ContainerType.ARRAY)
    var(di, 'BufTiempo', 'float', container=ContainerType.ARRAY)
    ovar(di, 'Ignorar', unreal.Actor.static_class(), array=True)
    ovar(di, 'CamComp', unreal.SceneComponent.static_class())

    # ======================= firmas =======================
    BAL = cls_path('BP_Balon')
    fn(bl, 'EnMano', outputs=[('Res', 'bool')])
    fn(bl, 'ActualizarLanzamiento', [('DT', 'float')])
    fn(bl, 'AlSoltar')
    fn(bl, 'AlAgarrar')
    fn(bl, 'MarcarVuelo')
    fn(bl, 'ComprobarAro')
    fn(bl, 'Congelar')
    fn(bl, 'Restaurar', [('T', 'Transform'), ('V', 'Vector'), ('W', 'Vector')])
    fn(bl, 'Devolver', [('P', 'Vector')])
    fn(bl, 'Resaltar', [('On', 'bool')])

    fn(ca, 'CentroAro', outputs=[('Res', 'Vector')])
    fn(ca, 'Resaltar', [('On', 'bool')])
    fn(ca, 'Destellar')
    fn(ca, 'ApagarDestello')

    fn(rl, 'Pulsar')
    fn(rl, 'Soltar')
    fn(rl, 'SetAyuda', [('Nv', 'int')])
    fn(rl, 'TicTac')
    fn(rl, 'Girar', [('Vel', 'float')])

    fn(ic, 'Mostrar', [('Txt', 'text'), ('Marca', 'Vector')])
    fn(ic, 'Ocultar')

    fn(zt, 'Resaltar', [('On', 'bool')])

    fn(sa, 'Desbloquear')
    fn(sa, 'JugadorDentro', outputs=[('Res', 'bool')])

    for f_, ins in [('Mostrar', []), ('Destellar', [('Texto', 'text')]), ('Grabar', []), ('Rebobinar', []),
                    ('PasoRebobinado', [('DT', 'float')]), ('FinRebobinado', []),
                    ('RegistrarLanzamiento', [('B', BAL), ('Vel', 'float')]), ('Encestar', [('B', BAL)]),
                    ('Fallo', [('B', BAL)]), ('BalonAgarrado', [('B', BAL)]), ('Devolver', [('B', BAL)]),
                    ('Desbloquear', []), ('EntrarPaso', [('P', 'int')]), ('AplicarAyuda', []), ('LimpiarAyudas', []),
                    ('ComprobarSinTiros', []), ('Completar', []), ('Siguiente', []), ('ActualizarPaso', []), ('ComprobarPared', []),
                    ('BuscarCamara', []), ('ColisionCabeza', []), ('Empujar', [('C', 'Vector'), ('P', 'Vector')])]:
        fn(di, f_, ins)
    fn(di, 'Golpea', [('A', 'Vector'), ('B', 'Vector')], [('Res', 'bool')])
    fn(di, 'VelocidadLanzamiento', [('P', 'Vector'), ('V', 'Vector')], [('Res', 'Vector')])
    fn(di, 'Parabola', [('P', 'Vector'), ('Dir', 'Vector')], [('Res', 'Vector')])

    for b in B.values():
        compile_bp(b)

    W = p4dsl.write

    # ======================= BALÓN =======================
    W(graph(bl, 'EnMano'), COMMON_GRAB, 'Balon.EnMano')
    W(graph(bl, 'ActualizarLanzamiento'), COMMON_THROW, 'Balon.Lanzamiento')
    W(graph(bl, 'AlSoltar'), '''
(fn AlSoltar ()
  (CallOf|BP_Director|RegistrarLanzamiento :self (Get|Director) :B self :Vel (Math|Vector|VectorLength :A (Get|Vel))))''', 'Balon.AlSoltar')
    W(graph(bl, 'AlAgarrar'), '''
(fn AlAgarrar ()
  (Set|EnVuelo false)
  (Set|TQuieto 0.0)
  (CallOf|BP_Director|BalonAgarrado :self (Get|Director) :B self))''', 'Balon.AlAgarrar')
    W(graph(bl, 'MarcarVuelo'), f'''
(fn MarcarVuelo ()
  (Set|EnVuelo true)
  (Set|TVuelo {NOW})
  (Set|ZAnt -1.0)
  (Set|PosSoltada (Transformation|GetWorldLocation :self (Get|Esfera))))''', 'Balon.MarcarVuelo')
    W(graph(bl, 'ComprobarAro'), f'''
(fn ComprobarAro ()
  (bind c (GetOf|BP_Director|Aro :self (Get|Director)))
  (bind p (Transformation|GetWorldLocation :self (Get|Esfera)))
  (bind dz (- (.z p) (.z c)))
  (if (and (<= dz 0.0) (> (Get|ZAnt) 0.0))
    (if (< (Math|Vector|Distance2D(Vector) :V1 p :V2 c) 18.0)
      (Set|EnVuelo false)
      (CallOf|BP_Director|Encestar :self (Get|Director) :B self)))
  (Set|ZAnt (- (.z (Transformation|GetWorldLocation :self (Get|Esfera))) (.z c)))
  (if (Get|EnVuelo)
    (if (> (- {NOW} (Get|TVuelo)) 4.0)
      (Set|EnVuelo false)
      (CallOf|BP_Director|Fallo :self (Get|Director) :B self))))''', 'Balon.ComprobarAro')
    W(graph(bl, 'Congelar'), '''
(fn Congelar ()
  (Set|EnVuelo false)
  (Physics|SetSimulatePhysics :self (Get|Esfera) :bSimulate false))''', 'Balon.Congelar')
    W(graph(bl, 'Restaurar'), '''
(fn Restaurar (T V W)
  (Set|EnVuelo false)
  (Set|TQuieto 0.0)
  (Transformation|SetActorTransform :self self :NewTransform T :bSweep false :bTeleport true)
  (Physics|SetSimulatePhysics :self (Get|Esfera) :bSimulate true)
  (Physics|SetPhysicsLinearVelocity :self (Get|Esfera) :NewVel V)
  (Physics|SetPhysicsAngularVelocityinDegrees :self (Get|Esfera) :NewAngVel W))''', 'Balon.Restaurar')
    W(graph(bl, 'Devolver'), f'''
(fn Devolver (P)
  (Set|EnVuelo false)
  (Set|TQuieto 0.0)
  (Physics|SetSimulatePhysics :self (Get|Esfera) :bSimulate false)
  (Transformation|SetActorLocationAndRotation :self self :NewLocation P :NewRotation {rotz(0.0)} :bSweep false :bTeleport true)
  (Physics|SetSimulatePhysics :self (Get|Esfera) :bSimulate true)
  (Physics|SetPhysicsLinearVelocity :self (Get|Esfera) :NewVel {vec(0, 0, 0)})
  (Physics|PutRigidBodytoSleep :self (Get|Esfera)))''', 'Balon.Devolver')
    W(graph(bl, 'Resaltar'), '''
(fn Resaltar (On)
  (if On
    (Rendering|Material|SetOverlayMaterial :self (Get|Mesh) :NewOverlayMaterial (Get|MatAyuda))
    (else (Rendering|Material|SetOverlayMaterial :self (Get|Mesh)))))''', 'Balon.Resaltar')
    gb = graph(bl, 'EventGraph')
    W(gb, f'''
(event EventBeginPlay
  (Set|Inicial (Transformation|GetActorTransform))
  (Set|TBote -1.0)
  (Physics|PutRigidBodytoSleep :self (Get|Esfera)))
(event EventTick (DeltaSeconds)
  (if (not (GetOf|BP_Director|Rebobinando :self (Get|Director)))
    (Call|ActualizarLanzamiento :DT DeltaSeconds)
    (if (Get|EnVuelo) (Call|ComprobarAro))
    (bind p (Transformation|GetWorldLocation :self (Get|Esfera)))
    (if (< (.z p) -150.0)
      (CallOf|BP_Director|Devolver :self (Get|Director) :B self))
    (if (and (not (Get|Agarrado)) (not (Get|EnVuelo)))
      (if (and (< (Math|Vector|VectorLength :A (Physics|GetPhysicsLinearVelocity :self (Get|Esfera))) 25.0) (< (.z p) 40.0))
        (Set|TQuieto (+ (Get|TQuieto) DeltaSeconds))
        (else (Set|TQuieto 0.0)))
      (if (> (Get|TQuieto) 2.5)
        (Set|TQuieto 0.0)
        (CallOf|BP_Director|Devolver :self (Get|Director) :B self)))))
(event Collision|EventHit (MyComp Other OtherComp bSelfMoved HitLocation HitNormal NormalImpulse Hit)
  (bind spd (Math|Vector|VectorLength :A (Physics|GetPhysicsLinearVelocity :self (Get|Esfera))))
  (if (and (> spd 120.0) (> (- {NOW} (Get|TBote)) 0.12))
    (Set|TBote {NOW})
    (Audio|PlaySoundatLocation :Sound "{snd('S_Bote')}" :Location HitLocation :VolumeMultiplier (Math|Float|Clamp(Float) :Value (/ spd 700.0) :Min 0.15 :Max 1.0) :PitchMultiplier 1.0)))''', 'Balon.Events')

    # ======================= CANASTA =======================
    W(graph(ca, 'CentroAro'), '''
(fn CentroAro ()
  (return (Math|Transform|TransformLocation :T (Transformation|GetActorTransform) :Location (Get|OffsetAro))))''', 'Canasta.Centro')
    W(graph(ca, 'Resaltar'), '''
(fn Resaltar (On)
  (Set|Ayuda On)
  (if On
    (Rendering|Material|SetOverlayMaterial :self (Get|Mesh) :NewOverlayMaterial (Get|MatAyuda))
    (else (Rendering|Material|SetOverlayMaterial :self (Get|Mesh)))))''', 'Canasta.Resaltar')
    W(graph(ca, 'Destellar'), '''
(fn Destellar ()
  (Rendering|Material|SetOverlayMaterial :self (Get|Mesh) :NewOverlayMaterial (Get|MatAcierto))
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "ApagarDestello" :Time 1.2 :bLooping false))''', 'Canasta.Destellar')
    W(graph(ca, 'ApagarDestello'), '''
(fn ApagarDestello ()
  (Call|Resaltar :On (Get|Ayuda)))''', 'Canasta.Apagar')

    # ======================= RELOJ =======================
    W(graph(rl, 'IntentarPegar'), ATTACH_TO_HAND, 'Reloj.Pegar')
    W(graph(rl, 'Pulsar'), f'''
(fn Pulsar ()
  (Set|TPulsado {NOW})
  (Transformation|SetRelativeLocation :self (Get|PivoteBoton) :NewLocation {vec(0, 0, -1.2)})
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Soltar" :Time 0.3 :bLooping false)
  {sound_at('S_Boton', '(Transformation|GetActorLocation)', 0.9)}
  {haptic('Left', 1.0)}
  {haptic('Right', 1.0)}
  (CallOf|BP_Director|Rebobinar :self (Get|Director)))''', 'Reloj.Pulsar')
    W(graph(rl, 'Soltar'), f'''
(fn Soltar ()
  (Transformation|SetRelativeLocation :self (Get|PivoteBoton) :NewLocation {vec(0, 0, 0)}))''', 'Reloj.Soltar')
    W(graph(rl, 'SetAyuda'), '''
(fn SetAyuda (Nv)
  (Set|Nivel Nv)
  (if (>= Nv 1)
    (Rendering|Material|SetOverlayMaterial :self (Get|Boton) :NewOverlayMaterial (Get|MatAyuda))
    (Rendering|Material|SetOverlayMaterial :self (Get|Base) :NewOverlayMaterial (Get|MatAyuda))
    (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "TicTac" :Time 1.0 :bLooping true)
    (else
      (Rendering|Material|SetOverlayMaterial :self (Get|Boton))
      (Rendering|Material|SetOverlayMaterial :self (Get|Base))
      (Utilities|Time|ClearTimerbyFunctionName :Object self :FunctionName "TicTac")))
  (Development|SetHiddeninGame :self (Get|Texto) :NewHidden (< Nv 2) :bPropagateToChildren false))''', 'Reloj.SetAyuda')
    W(graph(rl, 'TicTac'), f'''
(fn TicTac ()
  {sound_at('S_TicTac', '(Transformation|GetActorLocation)', 0.7)}
  (if (>= (Get|Nivel) 2)
    {haptic('Left', 0.4)}))''', 'Reloj.TicTac')
    W(graph(rl, 'Girar'), '''
(fn Girar (Vel)
  (Set|Girando Vel))''', 'Reloj.Girar')
    W(graph(rl, 'EventGraph'), f'''
(event EventBeginPlay
  (Set|TPulsado -10.0)
  (Call|IntentarPegar))
(event EventTick (DeltaSeconds)
  (if (not (Get|Pegado))
    (Call|IntentarPegar)
    (else
      (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|ManoOtra))
        (bind d (Math|Vector|Distance(Vector) :V1 (Transformation|GetWorldLocation :self (Get|ManoOtra)) :V2 (Transformation|GetWorldLocation :self (Get|Tecla))))
        (if (and (< d (Get|RadioPulsar)) (> (- {NOW} (Get|TPulsado)) 1.0))
          (Call|Pulsar)))))
  (if (!= (Get|Girando) 0.0)
    (Transformation|AddLocalRotation :self (Get|PivoteBoton) :DeltaRotation {rotz('(* (Get|Girando) DeltaSeconds)')})))''', 'Reloj.Events')

    # ======================= ICONO =======================
    W(graph(ic, 'IntentarPegar'), ATTACH_TO_HAND, 'Icono.Pegar')
    W(graph(ic, 'Mostrar'), '''
(fn Mostrar (Txt Marca)
  (Set|Visible true)
  (Rendering|Components|TextRender|SetText :self (Get|Texto) :Value Txt)
  (Transformation|SetRelativeLocation :self (Get|Marca) :NewLocation Marca)
  (Rendering|SetActorHiddenInGame :self self :bNewHidden false))''', 'Icono.Mostrar')
    W(graph(ic, 'Ocultar'), '''
(fn Ocultar ()
  (Set|Visible false)
  (Rendering|SetActorHiddenInGame :self self :bNewHidden true))''', 'Icono.Ocultar')
    W(graph(ic, 'EventGraph'), f'''
(event EventBeginPlay
  (Call|Ocultar)
  (Call|IntentarPegar))
(event EventTick (DeltaSeconds)
  (if (not (Get|Pegado))
    (Call|IntentarPegar))
  (if (Get|Visible)
    (bind cam {CAM})
    (bind rot (Math|Rotator|FindLookatRotation :Start (Transformation|GetWorldLocation :self (Get|Texto)) :Target cam))
    (Transformation|SetWorldRotation :self (Get|Texto) :NewRotation rot :bSweep false :bTeleport true)
    (Transformation|SetWorldRotation :self (Get|Flecha) :NewRotation rot :bSweep false :bTeleport true)))''', 'Icono.Events')

    # ======================= ZONA TRIPLE =======================
    W(graph(zt, 'Resaltar'), '''
(fn Resaltar (On)
  (if On
    (Rendering|Material|SetOverlayMaterial :self (Get|Pad) :NewOverlayMaterial (Get|MatAyuda))
    (else (Rendering|Material|SetOverlayMaterial :self (Get|Pad)))))''', 'Zona3.Resaltar')

    # ======================= SALIDA =======================
    W(graph(sa, 'Desbloquear'), '''
(fn Desbloquear ()
  (Set|Abierta true)
  (Rendering|Material|SetMaterial :self (Get|Pad) :ElementIndex 0 :Material (Get|MatAbierta))
  (Rendering|Material|SetMaterial :self (Get|MarcoI) :ElementIndex 0 :Material (Get|MatAbierta))
  (Rendering|Material|SetMaterial :self (Get|MarcoD) :ElementIndex 0 :Material (Get|MatAbierta))
  (Rendering|Material|SetMaterial :self (Get|MarcoS) :ElementIndex 0 :Material (Get|MatAbierta))
  (Rendering|Components|TextRender|SetTextRenderColor :self (Get|Texto) :Value (Utilities|Struct|MakeColor :R 60 :G 255 :B 90 :A 255)))''', 'Salida.Desbloquear')
    W(graph(sa, 'JugadorDentro'), f'''
(fn JugadorDentro ()
  (return (< (Math|Vector|Distance2D(Vector) :V1 {CAM} :V2 (Transformation|GetWorldLocation :self (Get|Pad))) (Get|RadioPad))))''', 'Salida.Dentro')
    W(graph(sa, 'EventGraph'), f'''
(event EventTick (DeltaSeconds)
  (if (and (Get|Abierta) (< (Get|Alfa) 1.0))
    (Set|Alfa (Math|Float|Min(Float) :A (+ (Get|Alfa) (/ DeltaSeconds 1.6)) :B 1.0))
    (Transformation|SetRelativeLocation :self (Get|Puerta) :NewLocation {vec(0, 0, '(+ 115.0 (* (Get|Alfa) 235.0))')})))''', 'Salida.Events')

    # ======================= DIRECTOR =======================
    write_director(di)

    # ======================= valores por defecto =======================
    set_cdo(bl, {'Factor': 1.15, 'MatAyuda': unreal.load_asset(f'{MATDIR}/MI_Pulso_Amarillo')})
    set_cdo(ca, {'OffsetAro': RIM_LOCAL, 'MatAyuda': unreal.load_asset(f'{MATDIR}/MI_Pulso_Amarillo'),
                 'MatAcierto': unreal.load_asset(f'{MATDIR}/MI_Pulso_Verde')})
    reloj_cdo.update({'RadioPulsar': 9.0, 'MatAyuda': unreal.load_asset(f'{MATDIR}/MI_Pulso_Verde')})
    set_cdo(rl, reloj_cdo)
    set_cdo(ic, icono_cdo)
    set_cdo(zt, {'MatAyuda': unreal.load_asset(f'{MATDIR}/MI_Pulso_Naranja')})
    set_cdo(sa, {'RadioPad': 55.0, 'MatAbierta': unreal.load_asset(f'{MATDIR}/MI_Neon_Verde')})
    set_cdo(di, {'SegundosRetroceso': 15.0, 'TirosMax': 5, 'Meta': 10, 'Radio3': 450.0, 'Intervalo': 0.2,
                 'HistorialMax': 300, 'DuracionRebobinado': 1.2, 'TAyuda1': 12.0, 'TAyuda2': 25.0,
                 'NivelSiguiente': 'L_Practica4_VR',
                 'SalaMin': unreal.Vector(-400, -450, -50), 'SalaMax': unreal.Vector(700, 450, 460), 'RadioCabeza': 12.0})

    for b in B.values():
        p4dsl.compile_and_report(b)
        EAL.save_loaded_asset(b)
    log('blueprints OK')


def write_director(di):
    W = p4dsl.write
    G = lambda n: graph(di, n)  # noqa: E731
    T = lambda s: f'(Utilities|Text|ToText(String) :InString {s})'  # noqa: E731
    I2S = lambda e: f'(Utilities|String|ToString(Integer) :InInt {e})'  # noqa: E731
    PANEL = '''
  (bind wo (UserInterface|GetUserWidgetObject :self (Get|Panel)))'''

    W(G('Mostrar'), f'''
(fn Mostrar ()
  {PANEL}
  (bind pts {cat(I2S('(Get|Puntos)'), '" / "', I2S('(Get|Meta)'))})
  (bind info {cat('"TIROS  "', I2S('(Get|Tiros)'), '" / "', I2S('(Get|TirosMax)'))})
  (bind m (CastTo|WBP_Panel :Object wo)
    (:then (CallOf|WBP_Panel|Actualizar :self m :Puntos {T('pts')} :Info {T('info')} :Pista {T('(Get|Pista)')}))
    (:CastFailed)))''', 'Dir.Mostrar')
    W(G('Destellar'), f'''
(fn Destellar (Texto)
  {PANEL}
  (bind m (CastTo|WBP_Panel :Object wo)
    (:then (CallOf|WBP_Panel|Destello :self m :Texto Texto))
    (:CastFailed)))''', 'Dir.Destellar')

    # --- grabación del pasado: una "foto" cada Intervalo segundos
    W(G('Grabar'), f'''
(fn Grabar ()
  (if (and (not (Get|Rebobinando)) (not (Get|Completado)))
    (for b (Get|Balones)
      (bind e (GetOf|BP_Balon|Esfera :self b))
      (Utilities|Array|Add :TargetArray (Get|BufT) :NewItem (Transformation|GetActorTransform :self b))
      (Utilities|Array|Add :TargetArray (Get|BufV) :NewItem (Physics|GetPhysicsLinearVelocity :self e))
      (Utilities|Array|Add :TargetArray (Get|BufW) :NewItem (Physics|GetPhysicsAngularVelocityinDegrees :self e)))
    (Utilities|Array|Add :TargetArray (Get|BufPuntos) :NewItem (Get|Puntos))
    (Utilities|Array|Add :TargetArray (Get|BufTiros) :NewItem (Get|Tiros))
    (Utilities|Array|Add :TargetArray (Get|BufTiempo) :NewItem {NOW})
    (if (> (Utilities|Array|Length :TargetArray (Get|BufTiempo)) (Get|HistorialMax))
      (Utilities|Array|RemoveIndex :TargetArray (Get|BufTiempo) :IndexToRemove 0)
      (Utilities|Array|RemoveIndex :TargetArray (Get|BufPuntos) :IndexToRemove 0)
      (Utilities|Array|RemoveIndex :TargetArray (Get|BufTiros) :IndexToRemove 0)
      (for _ (range (Get|N))
        (Utilities|Array|RemoveIndex :TargetArray (Get|BufT) :IndexToRemove 0)
        (Utilities|Array|RemoveIndex :TargetArray (Get|BufV) :IndexToRemove 0)
        (Utilities|Array|RemoveIndex :TargetArray (Get|BufW) :IndexToRemove 0)))))''', 'Dir.Grabar')

    # --- el reloj pide volver atrás
    W(G('Rebobinar'), f'''
(fn Rebobinar ()
  (if (or (Get|Rebobinando) (Get|Completado))
    (return))
  (bind n (Utilities|Array|Length :TargetArray (Get|BufTiempo)))
  (if (< n 2)
    (Call|Destellar :Texto "...")
    (return))
  (bind objetivo (- {NOW} (Get|SegundosRetroceso)))
  (Set|K 0)
  (for i (range n)
    (if (<= (Utilities|Array|Get(acopy) (Get|BufTiempo) i) objetivo)
      (Set|K i)))
  (Set|RebIni (Math|Conversions|ToFloat(Integer) :InInt (- n 1)))
  (Set|RebFin (Math|Conversions|ToFloat(Integer) :InInt (Get|K)))
  (Set|RebT 0.0)
  (Set|Rebobinando true)
  (for b (Get|Balones)
    (if (not (CallOf|BP_Balon|EnMano :self b))
      (CallOf|BP_Balon|Congelar :self b)))
  (CallOf|BP_Reloj|Girar :self (Get|Reloj) :Vel -900.0)
  (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager :PlayerIndex 0) :FromAlpha 0.0 :ToAlpha 0.3 :Duration 0.15 :Color (Utilities|Struct|MakeLinearColor :R 0.15 :G 0.45 :B 1.0 :A 1.0) :bShouldFadeAudio false :bHoldWhenFinished true)
  {sound2d('S_Rebobinar', 0.9)}
  {haptic('Left', 1.0)}
  {haptic('Right', 0.6)}
  (Call|Destellar :Texto (Utilities|Text|ToText(String) :InString {cat('"<< "', '(Utilities|String|ToString(Integer) :InInt (Math|Float|Round :A (Get|SegundosRetroceso)))', '" s"')})))''', 'Dir.Rebobinar')

    W(G('PasoRebobinado'), f'''
(fn PasoRebobinado (DT)
  (Set|RebT (+ (Get|RebT) DT))
  (bind a (Math|Float|Clamp(Float) :Value (/ (Get|RebT) (Get|DuracionRebobinado)) :Min 0.0 :Max 1.0))
  (Set|Idx (Math|Float|Round :A (+ (Get|RebIni) (* (- (Get|RebFin) (Get|RebIni)) a))))
  (for i (range (Get|N))
    (bind b (Utilities|Array|Get(acopy) (Get|Balones) i))
    (if (not (CallOf|BP_Balon|EnMano :self b))
      (Transformation|SetActorTransform :self b :NewTransform (Utilities|Array|Get(acopy) (Get|BufT) (+ (* (Get|Idx) (Get|N)) i)) :bSweep false :bTeleport true)))
  {PANEL}
  (bind pts {cat(I2S('(Utilities|Array|Get(acopy) (Get|BufPuntos) (Get|Idx))'), '" / "', I2S('(Get|Meta)'))})
  (bind info {cat('"TIROS  "', I2S('(Utilities|Array|Get(acopy) (Get|BufTiros) (Get|Idx))'), '" / "', I2S('(Get|TirosMax)'))})
  (if (>= a 1.0)
    (Call|FinRebobinado)
    (else
      (bind m (CastTo|WBP_Panel :Object wo)
        (:then (CallOf|WBP_Panel|Actualizar :self m :Puntos {T('pts')} :Info {T('info')} :Pista {T('"<<  <<  <<"')}))
        (:CastFailed)))))''', 'Dir.PasoRebobinado')

    W(G('FinRebobinado'), f'''
(fn FinRebobinado ()
  (Set|Puntos (Utilities|Array|Get(acopy) (Get|BufPuntos) (Get|K)))
  (Set|Tiros (Utilities|Array|Get(acopy) (Get|BufTiros) (Get|K)))
  (for i (range (Get|N))
    (bind b (Utilities|Array|Get(acopy) (Get|Balones) i))
    (bind j (+ (* (Get|K) (Get|N)) i))
    (if (not (CallOf|BP_Balon|EnMano :self b))
      (CallOf|BP_Balon|Restaurar :self b :T (Utilities|Array|Get(acopy) (Get|BufT) j) :V (Utilities|Array|Get(acopy) (Get|BufV) j) :W (Utilities|Array|Get(acopy) (Get|BufW) j))))
  (Utilities|Array|Resize :TargetArray (Get|BufTiempo) :Size (+ (Get|K) 1))
  (Utilities|Array|Resize :TargetArray (Get|BufPuntos) :Size (+ (Get|K) 1))
  (Utilities|Array|Resize :TargetArray (Get|BufTiros) :Size (+ (Get|K) 1))
  (Utilities|Array|Resize :TargetArray (Get|BufT) :Size (* (+ (Get|K) 1) (Get|N)))
  (Utilities|Array|Resize :TargetArray (Get|BufV) :Size (* (+ (Get|K) 1) (Get|N)))
  (Utilities|Array|Resize :TargetArray (Get|BufW) :Size (* (+ (Get|K) 1) (Get|N)))
  (Set|Desfase (- {NOW} (Utilities|Array|Get(acopy) (Get|BufTiempo) (Get|K))))
  (for i (range (+ (Get|K) 1))
    (Utilities|Array|SetArrayElem :TargetArray (Get|BufTiempo) :Index i :Item (+ (Utilities|Array|Get(acopy) (Get|BufTiempo) i) (Get|Desfase)) :bSizeToFit false))
  (Set|Rebobinando false)
  (CallOf|BP_Reloj|Girar :self (Get|Reloj) :Vel 0.0)
  (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager :PlayerIndex 0) :FromAlpha 0.3 :ToAlpha 0.0 :Duration 0.5 :Color (Utilities|Struct|MakeLinearColor :R 0.15 :G 0.45 :B 1.0 :A 1.0) :bShouldFadeAudio false :bHoldWhenFinished false)
  (if (== (Get|Paso) 4)
    (if (> (Get|Tiros) 0)
      (Call|EntrarPaso :P 3)))
  (Call|Mostrar))''', 'Dir.FinRebobinado')

    W(G('RegistrarLanzamiento'), f'''
(fn RegistrarLanzamiento (B Vel)
  (if (or (or (Get|Rebobinando) (Get|Completado)) (< Vel 150.0))
    (return))
  (if (<= (Get|Tiros) 0)
    (Call|Destellar :Texto "SIN TIROS")
    {sound2d('S_SinTiros', 0.8)}
    (if (!= (Get|Paso) 4) (Call|EntrarPaso :P 4))
    (return))
  (Set|Tiros (- (Get|Tiros) 1))
  (CallOf|BP_Balon|MarcarVuelo :self B)
  {sound_at('S_Lanzar', '(Transformation|GetActorLocation :self B)', 0.7)}
  (if (== (Get|Paso) 1)
    (Call|EntrarPaso :P 2))
  (Call|Mostrar))''', 'Dir.Lanzamiento')

    W(G('Encestar'), f'''
(fn Encestar (B)
  (bind d (Math|Vector|Distance2D(Vector) :V1 (GetOf|BP_Balon|PosSoltada :self B) :V2 (Get|Aro)))
  (if (> d (Get|Radio3))
    (Set|Puntos (+ (Get|Puntos) 3))
    (Call|Destellar :Texto "TRIPLE! +3")
    {sound2d('S_Triple')}
    (else
      (Set|Puntos (+ (Get|Puntos) 2))
      (Call|Destellar :Texto "CANASTA! +2")
      {sound2d('S_Canasta')}))
  (CallOf|BP_Canasta|Destellar :self (Get|Canasta))
  {haptic('Right', 0.8)}
  {haptic('Left', 0.8)}
  (Call|Mostrar)
  (if (and (>= (Get|Puntos) (Get|Meta)) (not (Get|Desbloqueado)))
    (Call|Desbloquear)
    (else (Call|ComprobarSinTiros))))''', 'Dir.Encestar')

    W(G('Fallo'), f'''
(fn Fallo (B)
  {sound_at('S_Fallo', '(Transformation|GetActorLocation :self B)', 0.6)}
  (Call|ComprobarSinTiros))''', 'Dir.Fallo')

    W(G('ComprobarSinTiros'), '''
(fn ComprobarSinTiros ()
  (if (and (<= (Get|Tiros) 0) (not (Get|Desbloqueado)))
    (if (!= (Get|Paso) 4)
      (Call|Destellar :Texto "SIN TIROS")
      (Call|EntrarPaso :P 4))))''', 'Dir.SinTiros')

    W(G('BalonAgarrado'), f'''
(fn BalonAgarrado (B)
  {sound_at('S_Agarrar', '(Transformation|GetActorLocation :self B)', 0.6)}
  (if (== (Get|Paso) 0)
    (Call|EntrarPaso :P 1)))''', 'Dir.Agarrado')

    W(G('Devolver'), f'''
(fn Devolver (B)
  (Set|Idx 0)
  (for j (range (Get|N))
    (if (== (Utilities|Array|Get(acopy) (Get|Balones) j) B)
      (Set|Idx j)))
  (bind i (Get|Idx))
  (bind cam {CAM})
  (bind da (Math|Vector|Distance2D(Vector) :V1 cam :V2 (Utilities|Array|Get(acopy) (Get|RackA) 0)))
  (bind db (Math|Vector|Distance2D(Vector) :V1 cam :V2 (Utilities|Array|Get(acopy) (Get|RackB) 0)))
  (if (<= da db)
    (CallOf|BP_Balon|Devolver :self B :P (Utilities|Array|Get(acopy) (Get|RackA) i))
    (else (CallOf|BP_Balon|Devolver :self B :P (Utilities|Array|Get(acopy) (Get|RackB) i))))
  {sound_at('S_Agarrar', '(Transformation|GetActorLocation :self B)', 0.5)})''', 'Dir.Devolver')

    W(G('Desbloquear'), f'''
(fn Desbloquear ()
  (Set|Desbloqueado true)
  (CallOf|BP_Salida|Desbloquear :self (Get|Salida))
  {sound2d('S_Desbloqueo')}
  (Call|Destellar :Texto "META! A LA SALIDA")
  (Call|EntrarPaso :P 5))''', 'Dir.Desbloquear')

    W(G('EntrarPaso'), f'''
(fn EntrarPaso (P)
  (Set|Paso P)
  (Set|TPaso {NOW})
  (Set|Ayuda 0)
  (Call|AplicarAyuda))''', 'Dir.EntrarPaso')

    W(G('LimpiarAyudas'), '''
(fn LimpiarAyudas ()
  (for b (Get|Balones)
    (CallOf|BP_Balon|Resaltar :self b :On false))
  (CallOf|BP_Canasta|Resaltar :self (Get|Canasta) :On false)
  (CallOf|BP_ZonaTriple|Resaltar :self (Get|Zona3) :On false)
  (CallOf|BP_Reloj|SetAyuda :self (Get|Reloj) :Nv 0)
  (CallOf|BP_Icono|Ocultar :self (Get|IconoDer))
  (CallOf|BP_Icono|Ocultar :self (Get|IconoIzq))
  (Set|Pista ""))''', 'Dir.Limpiar')

    # Ayuda progresiva por paso: 0 = nada/sutil, 1 = señal (brillo), 2 = indicación explícita (icono + texto)
    GRIP = vec(2, 0, -3)
    STICK = vec(1, 0, 3)
    W(G('AplicarAyuda'), f'''
(fn AplicarAyuda ()
  (Call|LimpiarAyudas)
  (bind a (Get|Ayuda))
  (bind p (Get|Paso))
  (if (and (== p 0) (>= a 1))
    (for b (Get|Balones) (CallOf|BP_Balon|Resaltar :self b :On true)))
  (if (and (== p 0) (>= a 2))
    (CallOf|BP_Icono|Mostrar :self (Get|IconoDer) :Txt "GRIP" :Marca {GRIP})
    (Set|Pista "Acerca la mano a un balón y aprieta el botón lateral (GRIP)"))
  (if (and (== p 1) (>= a 1))
    (CallOf|BP_Canasta|Resaltar :self (Get|Canasta) :On true))
  (if (and (== p 1) (>= a 2))
    (CallOf|BP_Icono|Mostrar :self (Get|IconoDer) :Txt "SUELTA GRIP" :Marca {GRIP})
    (Set|Pista "Mueve el brazo hacia el aro y suelta el GRIP para lanzar"))
  (if (== p 2)
    (CallOf|BP_ZonaTriple|Resaltar :self (Get|Zona3) :On true))
  (if (and (== p 2) (>= a 2))
    (CallOf|BP_Icono|Mostrar :self (Get|IconoDer) :Txt "STICK ARRIBA" :Marca {STICK})
    (Set|Pista "Empuja el stick, apunta a la zona naranja y suelta para teletransportarte"))
  (if (== p 4)
    (CallOf|BP_Reloj|SetAyuda :self (Get|Reloj) :Nv (select (>= a 1) 2 1)))
  (if (and (== p 4) (>= a 1))
    (CallOf|BP_Icono|Mostrar :self (Get|IconoIzq) :Txt "PULSA EL RELOJ" :Marca {vec(0, 0, 0)})
    (Set|Pista "Pulsa el botón del reloj de tu muñeca con la otra mano: volverás 15 s atrás"))
  (if (and (== p 5) (>= a 2))
    (CallOf|BP_Icono|Mostrar :self (Get|IconoDer) :Txt "VE A LA SALIDA" :Marca {STICK})
    (Set|Pista "Teletranspórtate a la salida verde"))
  (Call|Mostrar))''', 'Dir.AplicarAyuda')

    W(G('ActualizarPaso'), f'''
(fn ActualizarPaso ()
  (bind t (- {NOW} (Get|TPaso)))
  (bind nv (select (> t (Get|TAyuda2)) 2 (select (> t (Get|TAyuda1)) 1 0)))
  (if (and (> nv (Get|Ayuda)) (!= (Get|Paso) 3))
    (Set|Ayuda nv)
    {sound2d('S_Pista', 0.6)}
    (Call|AplicarAyuda))
  (bind cam {CAM})
  (if (== (Get|Paso) 2)
    (if (> (Math|Vector|Distance2D(Vector) :V1 cam :V2 (Get|Aro)) (Get|Radio3))
      (Call|Destellar :Texto "ZONA DE TRIPLE")
      (Call|EntrarPaso :P 3)))
  (if (== (Get|Paso) 5)
    (if (CallOf|BP_Salida|JugadorDentro :self (Get|Salida))
      (Call|Completar))))''', 'Dir.ActualizarPaso')

    W(G('Completar'), f'''
(fn Completar ()
  (Set|Completado true)
  (Set|Paso 6)
  (Call|LimpiarAyudas)
  (Set|Pista "Siguiente: la experiencia principal")
  (Call|Mostrar)
  (Call|Destellar :Texto "TUTORIAL COMPLETADO!")
  {sound2d('S_Victoria')}
  {haptic('Left', 1.0)}
  {haptic('Right', 1.0)}
  (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager :PlayerIndex 0) :FromAlpha 0.0 :ToAlpha 1.0 :Duration 3.0 :Color (Utilities|Struct|MakeLinearColor :R 1.0 :G 1.0 :B 1.0 :A 1.0) :bShouldFadeAudio true :bHoldWhenFinished true)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Siguiente" :Time 4.0 :bLooping false))''', 'Dir.Completar')

    W(G('Siguiente'), '''
(fn Siguiente ()
  (Game|OpenLevel(byName) :LevelName (Get|NivelSiguiente) :bAbsolute true :Options ""))''', 'Dir.Siguiente')

    W(G('EventGraph'), f'''
(event EventBeginPlay
  (Set|Aro (CallOf|BP_Canasta|CentroAro :self (Get|Canasta)))
  (for b (Get|Balones)
    (SetOf|BP_Balon|Director :self b :Director self))
  (SetOf|BP_Reloj|Director :self (Get|Reloj) :Director self)
  (SetOf|BP_Canasta|Director :self (Get|Canasta) :Director self)
  (Set|N (Utilities|Array|Length :TargetArray (Get|Balones)))
  (Set|Tiros (Get|TirosMax))
  (Set|Puntos 0)
  (bind xrv (Fn|/Script/XRBase.HeadMountedDisplayFunctionLibrary:GetVersionString))
  (Set|Asistido (or (Get|ForzarAsistido) (Utilities|String|Contains :SearchIn xrv :Substring "Simulator" :bUseCase false :bSearchFromEnd false)))
  (Development|PrintString :InString (Utilities|String|Append :A "P4 XR runtime: " :B xrv) :bPrintToScreen false :bPrintToLog true)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Grabar" :Time (Get|Intervalo) :bLooping true)
  (Call|EntrarPaso :P 0))
(event EventTick (DeltaSeconds)
  (if (not (Get|Completado))
    (Call|ColisionCabeza)
    (Call|ComprobarPared))
  (if (Get|Rebobinando)
    (Call|PasoRebobinado :DT DeltaSeconds)
    (else
      (if (not (Get|Completado))
        (Call|ActualizarPaso)))))''', 'Dir.Events')

    # Confort: si la cabeza atraviesa una pared (en VR no se puede bloquear al jugador), la vista funde a negro.
    W(G('ComprobarPared'), f'''
(fn ComprobarPared ()
  (bind c {CAM})
  (bind mn (Get|SalaMin))
  (bind mx (Get|SalaMax))
  (bind fuera (or (or (< (.x c) (+ (.x mn) 10.0)) (> (.x c) (- (.x mx) 10.0)))
                  (or (< (.y c) (+ (.y mn) 10.0)) (> (.y c) (- (.y mx) 10.0)))))
  (if (and fuera (not (Get|EnPared)))
    (Set|EnPared true)
    (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager :PlayerIndex 0) :FromAlpha 0.0 :ToAlpha 1.0 :Duration 0.25 :Color (Utilities|Struct|MakeLinearColor :R 0.0 :G 0.0 :B 0.0 :A 1.0) :bShouldFadeAudio false :bHoldWhenFinished true))
  (if (and (not fuera) (Get|EnPared))
    (Set|EnPared false)
    (CameraFades|StartCameraFade :self (Game|GetPlayerCameraManager :PlayerIndex 0) :FromAlpha 1.0 :ToAlpha 0.0 :Duration 0.25 :Color (Utilities|Struct|MakeLinearColor :R 0.0 :G 0.0 :B 0.0 :A 1.0) :bShouldFadeAudio false :bHoldWhenFinished false)))''', 'Dir.Pared')

    # Colisión de la cabeza: si la cámara (HMD) va a entrar en una pared/mesa, se desplaza el pawn en sentido
    # contrario (como un empujón suave) y se permite deslizar por el eje libre. Saltos > 60 cm = teletransporte.
    W(G('BuscarCamara'), '''
(fn BuscarCamara ()
  (bind pawn (Game|GetPlayerPawn :PlayerIndex 0))
  (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object pawn)
    (Utilities|Array|Clear :TargetArray (Get|Ignorar))
    (Utilities|Array|Add :TargetArray (Get|Ignorar) :NewItem pawn)
    (for b (Get|Balones)
      (Utilities|Array|Add :TargetArray (Get|Ignorar) :NewItem b))
    (Utilities|Array|Add :TargetArray (Get|Ignorar) :NewItem (Get|Reloj))
    (Utilities|Array|Add :TargetArray (Get|Ignorar) :NewItem (Get|IconoDer))
    (Utilities|Array|Add :TargetArray (Get|Ignorar) :NewItem (Get|IconoIzq))
    (bind sc (Utilities|Casting|CastToSceneComponent :Object (Actor|GetComponentbyClass :self pawn :ComponentClass "/Script/Engine.CameraComponent"))
      (:then (Set|CamComp sc))
      (:CastFailed))))''', 'Dir.BuscarCamara')
    W(G('Golpea'), '''
(fn Golpea (A B)
  (bind (hit ok) (Fn|/Script/Engine.KismetSystemLibrary:SphereTraceSingle :Start A :End B :Radius (Get|RadioCabeza) :TraceChannel "TraceTypeQuery1" :bTraceComplex false :ActorsToIgnore (Get|Ignorar) :DrawDebugType "None" :bIgnoreSelf true))
  (bind (hblk hini htime hdist hloc himp hnrm) (Fn|/Script/Engine.GameplayStatics:BreakHitResult :Hit hit))
  (bind nz (.z hnrm))
  (return (and (and ok (not hini)) (< (* nz nz) 0.5))))''', 'Dir.Golpea')
    W(G('ColisionCabeza'), '''
(fn ColisionCabeza ()
  (if (not (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|CamComp)))
    (Call|BuscarCamara))
  (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|CamComp))
    (bind c (Transformation|GetWorldLocation :self (Get|CamComp)))
    (bind p (Get|PrevCam))
    (bind d (Math|Vector|Distance(Vector) :V1 c :V2 p))
    (if (or (not (Get|TienePrev)) (> d 60.0))
      (Set|PrevCam c)
      (Set|TienePrev true)
      (else
        (if (> d 0.3)
          (if (Call|Golpea :A p :B c)
            (Call|Empujar :C c :P p)
            (else (Set|PrevCam c))))))))''', 'Dir.Cabeza')
    W(G('Empujar'), f'''
(fn Empujar (C P)
  (bind pawn (Game|GetPlayerPawn :PlayerIndex 0))
  (bind sx {vec('(.x C)', '(.y P)', '(.z C)')})
  (bind sy {vec('(.x P)', '(.y C)', '(.z C)')})
  (if (not (Call|Golpea :A P :B sx))
    (Transformation|AddActorWorldOffset :self pawn :DeltaLocation {vec(0.0, '(- (.y P) (.y C))', 0.0)} :bSweep false :bTeleport true)
    (Set|PrevCam sx)
    (else
      (if (not (Call|Golpea :A P :B sy))
        (Transformation|AddActorWorldOffset :self pawn :DeltaLocation {vec('(- (.x P) (.x C))', 0.0, 0.0)} :bSweep false :bTeleport true)
        (Set|PrevCam sy)
        (else
          (Transformation|AddActorWorldOffset :self pawn :DeltaLocation {vec('(- (.x P) (.x C))', '(- (.y P) (.y C))', 0.0)} :bSweep false :bTeleport true)
          (Set|PrevCam {vec('(.x P)', '(.y P)', '(.z C)')}))))))''', 'Dir.Empujar')
    # Lanzamiento asistido (solo en el Meta XR Simulator o con ForzarAsistido): con teclado/ratón la mano no puede
    # coger velocidad, así que una suelta lenta lanza el balón hacia donde mira el jugador con la parábola justa
    # para llegar a la altura del aro. En gafas reales (Asistido = false) se usa siempre la velocidad de la mano.
    W(G('VelocidadLanzamiento'), f'''
(fn VelocidadLanzamiento (P V)
  (if (and (Get|Asistido) (< (Math|Vector|VectorLength :A V) 250.0))
    (bind yaw (.yaw (Camera|GetCameraRotation :self (Game|GetPlayerCameraManager :PlayerIndex 0))))
    (bind mira (Fn|/Script/Engine.KismetMathLibrary:GetForwardVector :InRot {rotz('yaw')}))
    (bind haciaAro (Fn|/Script/Engine.KismetMathLibrary:Normal :A {vec('(- (.x (Get|Aro)) (.x P))', '(- (.y (Get|Aro)) (.y P))', 0.0)} :Tolerance 0.0001))
    (if (> (Fn|/Script/Engine.KismetMathLibrary:Dot_VectorVector :A mira :B haciaAro) 0.966)
      (bind r1 (Call|Parabola :P P :Dir haciaAro))
      (return r1)
      (else
        (bind r2 (Call|Parabola :P P :Dir mira))
        (return r2))))
  (return (Math|Vector|ClampVectorSize :A V :Min 0.0 :Max 1800.0)))''', 'Dir.VelLanz')
    W(G('Parabola'), f'''
(fn Parabola (P Dir)
  (bind aro (Get|Aro))
  (bind objetivo (Math|Vector|MakeVector :X (- (.x aro) (* (.x Dir) 3.0)) :Y (- (.y aro) (* (.y Dir) 3.0)) :Z (+ (.z aro) 6.0)))
  (bind d (Math|Vector|Distance2D(Vector) :V1 P :V2 objetivo))
  (bind tv (Math|Float|Clamp(Float) :Value (/ d 300.0) :Min 0.9 :Max 1.6))
  (bind vz (+ (/ (- (.z objetivo) (.z P)) tv) (* 490.0 tv)))
  (return (+ (* Dir (/ d tv)) {vec(0.0, 0.0, 'vz')})))''', 'Dir.Parabola')


def main():
    limpiar_pc()
    for f in (build_materials, setup_models, import_sounds, build_widget, build_blueprints):
        try:
            f()
        except Exception:
            log(f'{f.__name__} FAIL', traceback.format_exc())
    log('==== ERRORES DSL/COMPILACION:', len(p4dsl.ERRORS))
    for e in p4dsl.ERRORS:
        log(e)
    open(os.path.join(TOOLS, 'build_assets_p4.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))


if not os.environ.get('P4_SOLO_HELPERS'):
    main()
