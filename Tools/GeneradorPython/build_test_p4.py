"""Crea un nivel de prueba (copia del principal + BP_Prueba) para verificar la lógica sin gafas.

La prueba: canasta simulada (balón soltado sobre el aro), rebobinado y comprobación del estado.
Todo va a /Game/P4Tmp (no forma parte de la entrega).
"""
import os
import sys
import traceback

import unreal

TOOLS = os.path.dirname(os.path.abspath(__file__))
MANO = (-150.0, -330.0, 150.0)   # mano izquierda de muestra (rincón vacío) para fotografiar el reloj
sys.path.insert(0, TOOLS)
import p4dsl  # noqa: E402
from p4dsl import BT  # noqa: E402

LOG = []
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
p4dsl.CLASSES['BP_Director'] = '/Game/Practica4/Blueprints/BP_Director.BP_Director_C'
p4dsl.CLASSES['BP_Balon'] = '/Game/Practica4/Blueprints/BP_Balon.BP_Balon_C'
p4dsl.CLASSES['BP_Reloj'] = '/Game/Practica4/Blueprints/BP_Reloj.BP_Reloj_C'


def main():
    for p in ('/Game/P4Tmp/L_Prueba', '/Game/P4Tmp/BP_Prueba'):
        if EAL.does_asset_exist(p):
            EAL.delete_asset(p)
    bp = BT.create('/Game/P4Tmp', 'BP_Prueba', unreal.Actor.static_class())
    BT.add_object_variable(bp, 'D', unreal.load_class(None, p4dsl.CLASSES['BP_Director']))
    BT.add_object_variable(bp, 'B0', unreal.load_class(None, p4dsl.CLASSES['BP_Balon']))
    for cam in ('Cam1', 'Cam2'):
        BT.add_object_variable(bp, cam, unreal.Actor.static_class())
        unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, cam, True)
    BT.add_variable(bp, 'Empuje', 'bool')
    for f in ('Paso1', 'Paso2', 'Paso3', 'Paso4', 'Paso5', 'Paso6', 'Paso7', 'Paso8', 'Paso9', 'Foto1', 'Foto2', 'Foto3', 'Disparo', 'Rastreo', 'Informe', 'Salir'):
        BT.add_function_graph(bp, f)
    BT.add_function_graph(bp, 'Log')
    g = BT.get_graph(bp, 'Log')
    BT.add_function_param(g, 'Etiqueta', 'string', True)
    BT.compile_blueprint(bp)
    W = p4dsl.write
    W(BT.get_graph(bp, 'Log'), '''
(fn Log (Etiqueta)
  (bind loc (Transformation|GetActorLocation :self (Get|B0)))
  (bind s1 (Utilities|String|Append :A Etiqueta :B " puntos="))
  (bind s2 (Utilities|String|Append :A s1 :B (Utilities|String|ToString(Integer) :InInt (GetOf|BP_Director|Puntos :self (Get|D)))))
  (bind s3 (Utilities|String|Append :A s2 :B " tiros="))
  (bind s4 (Utilities|String|Append :A s3 :B (Utilities|String|ToString(Integer) :InInt (GetOf|BP_Director|Tiros :self (Get|D)))))
  (bind s5 (Utilities|String|Append :A s4 :B " paso="))
  (bind s6 (Utilities|String|Append :A s5 :B (Utilities|String|ToString(Integer) :InInt (GetOf|BP_Director|Paso :self (Get|D)))))
  (bind s7 (Utilities|String|Append :A s6 :B " hist="))
  (bind s8 (Utilities|String|Append :A s7 :B (Utilities|String|ToString(Integer) :InInt (Utilities|Array|Length :TargetArray (GetOf|BP_Director|BufTiempo :self (Get|D))))))
  (bind s9 (Utilities|String|Append :A s8 :B " balon="))
  (bind s10 (Utilities|String|Append :A s9 :B (Utilities|String|ToString(Vector) :InVec loc)))
  (Development|PrintString :InString (Utilities|String|Append :A "P4TEST " :B s10) :bPrintToScreen false :bPrintToLog true))''', 'Prueba.Log')
    W(BT.get_graph(bp, 'Paso1'), '''
(fn Paso1 ()
  (Call|Log :Etiqueta "INICIO")
  (Game|Player|SetViewTargetwithBlend :self (Game|GetPlayerController :PlayerIndex 0) :NewViewTarget (Get|Cam2) :BlendTime 0.0)
  (bind aro (GetOf|BP_Director|Aro :self (Get|D)))
  (Physics|SetSimulatePhysics :self (GetOf|BP_Balon|Esfera :self (Get|B0)) :bSimulate true)
  (Transformation|SetActorLocation :self (Get|B0) :NewLocation (+ aro (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z 40.0)) :bSweep false :bTeleport true)
  (Physics|SetPhysicsLinearVelocity :self (GetOf|BP_Balon|Esfera :self (Get|B0)) :NewVel (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z -150.0))
  (CallOf|BP_Director|RegistrarLanzamiento :self (Get|D) :B (Get|B0) :Vel 500.0)
  (Call|Log :Etiqueta "LANZADO"))''', 'Prueba.Paso1')
    W(BT.get_graph(bp, 'Paso2'), '''
(fn Paso2 ()
  (Call|Log :Etiqueta "TRAS_CANASTA")
  (Development|ExecuteConsoleCommand :Command "HighResShot 1600x900"))''', 'Prueba.Paso2')
    W(BT.get_graph(bp, 'Paso3'), '''
(fn Paso3 ()
  (Call|Log :Etiqueta "ANTES_REBOBINAR")
  (Game|Player|SetViewTargetwithBlend :self (Game|GetPlayerController :PlayerIndex 0) :NewViewTarget (Get|Cam1) :BlendTime 0.0)
  (CallOf|BP_Director|Rebobinar :self (Get|D))
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Informe" :Time 0.6 :bLooping false))''', 'Prueba.Paso3')
    W(BT.get_graph(bp, 'Informe'), '''
(fn Informe ()
  (Development|ExecuteConsoleCommand :Command "HighResShot 1600x900"))''', 'Prueba.Informe')
    W(BT.get_graph(bp, 'Paso4'), '''
(fn Paso4 ()
  (Call|Log :Etiqueta "TRAS_REBOBINAR")
  (for _ (range 6)
    (CallOf|BP_Director|RegistrarLanzamiento :self (Get|D) :B (Get|B0) :Vel 500.0))
  (Call|Log :Etiqueta "SIN_TIROS"))''', 'Prueba.Paso4')
    W(BT.get_graph(bp, 'Paso5'), '''
(fn Paso5 ()
  (Call|Log :Etiqueta "FIN")
  (Development|ExecuteConsoleCommand :Command "HighResShot 1600x900")
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso6" :Time 1.5 :bLooping false))''', 'Prueba.Paso5')
    W(BT.get_graph(bp, 'Paso6'), '''
(fn Paso6 ()
  (Transformation|AddActorWorldOffset :self (Game|GetPlayerPawn :PlayerIndex 0) :DeltaLocation (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z 160.0) :bSweep false :bTeleport true)
  (Set|Empuje true)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso7" :Time 2.5 :bLooping false))''', 'Prueba.Paso6')
    W(BT.get_graph(bp, 'Paso7'), '''
(fn Paso7 ()
  (Set|Empuje false)
  (Development|PrintString :InString (Utilities|String|Append :A "P4TEST PARED camY=" :B (Utilities|String|ToString(Float) :InDouble (.y (Transformation|GetWorldLocation :self (GetOf|BP_Director|CamComp :self (Get|D)))))) :bPrintToScreen false :bPrintToLog true)
  (Set|Empuje false)
  (CallOf|BP_Director|Rebobinar :self (Get|D))
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso8" :Time 2.5 :bLooping false))''', 'Prueba.Paso7')
    W(BT.get_graph(bp, 'Paso8'), '''
(fn Paso8 ()
  (Game|Player|SetViewTargetwithBlend :self (Game|GetPlayerController :PlayerIndex 0) :NewViewTarget (Get|Cam2) :BlendTime 0.0)
  (SetOf|BP_Director|Asistido :self (Get|D) :Asistido true)
  (bind p (Transformation|GetActorLocation :self (Get|Cam2)))
  (Physics|SetSimulatePhysics :self (GetOf|BP_Balon|Esfera :self (Get|B0)) :bSimulate true)
  (Transformation|SetActorLocation :self (Get|B0) :NewLocation p :bSweep false :bTeleport true)
  (bind v (CallOf|BP_Director|VelocidadLanzamiento :self (Get|D) :P p :V (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z 0.0)))
  (Physics|SetPhysicsLinearVelocity :self (GetOf|BP_Balon|Esfera :self (Get|B0)) :NewVel v)
  (CallOf|BP_Director|RegistrarLanzamiento :self (Get|D) :B (Get|B0) :Vel (Math|Vector|VectorLength :A v))
  (Development|PrintString :InString (Utilities|String|Append :A "P4TEST VEL_ASISTIDA " :B (Utilities|String|ToString(Vector) :InVec v)) :bPrintToScreen false :bPrintToLog true)
  (Call|Log :Etiqueta "ASISTIDO_ANTES")
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Rastreo" :Time 0.1 :bLooping true)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso9" :Time 3.0 :bLooping false))''', 'Prueba.Paso8')
    W(BT.get_graph(bp, 'Paso9'), '''
(fn Paso9 ()
  (Utilities|Time|ClearTimerbyFunctionName :Object self :FunctionName "Rastreo")
  (Call|Log :Etiqueta "ASISTIDO_DESPUES")
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Foto1" :Time 0.2 :bLooping false))''', 'Prueba.Paso9')
    for i, (off, nxt) in enumerate([((0, -6, 32), 'Foto2'), ((30, 2, 8), 'Foto3'), ((-30, 2, 8), 'Salir')], 1):
        W(BT.get_graph(bp, f'Foto{i}'), f'''
(fn Foto{i} ()
  (bind loc (Math|Vector|MakeVector :X {MANO[0]} :Y {MANO[1] + 3.0} :Z {MANO[2]}))
  (bind cp (+ loc (Math|Vector|MakeVector :X {float(off[0])} :Y {float(off[1])} :Z {float(off[2])})))
  (Transformation|SetActorLocationAndRotation :self (Get|Cam1) :NewLocation cp :NewRotation (Fn|/Script/Engine.KismetMathLibrary:FindLookAtRotation :Start cp :Target loc) :bSweep false :bTeleport true)
  (Game|Player|SetViewTargetwithBlend :self (Game|GetPlayerController :PlayerIndex 0) :NewViewTarget (Get|Cam1) :BlendTime 0.0)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Disparo" :Time 0.4 :bLooping false)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "{nxt}" :Time 1.5 :bLooping false))''', f'Prueba.Foto{i}')
    W(BT.get_graph(bp, 'Rastreo'), '''
(fn Rastreo ()
  (Call|Log :Etiqueta "TRAY"))''', 'Prueba.Rastreo')
    W(BT.get_graph(bp, 'Disparo'), '''
(fn Disparo ()
  (Development|ExecuteConsoleCommand :Command "HighResShot 1200x900"))''', 'Prueba.Disparo')
    W(BT.get_graph(bp, 'Salir'), '''
(fn Salir ()
  (Game|QuitGame :SpecificPlayer (Game|GetPlayerController :PlayerIndex 0) :QuitPreference "Quit" :bIgnorePlatformRestrictions true))''', 'Prueba.Paso5')
    W(BT.get_graph(bp, 'EventGraph'), '''
(event EventBeginPlay
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso1" :Time 2.0 :bLooping false)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso2" :Time 5.0 :bLooping false)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso3" :Time 9.0 :bLooping false)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso4" :Time 12.0 :bLooping false)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso5" :Time 15.0 :bLooping false)
  (bind dd (CastTo|BP_Director :Object (Actor|GetActorOfClass :ActorClass "/Game/Practica4/Blueprints/BP_Director.BP_Director_C"))
    (:then (Set|D dd) (SetOf|BP_Reloj|RadioPulsar :self (GetOf|BP_Director|Reloj :self dd) :RadioPulsar -1.0))
    (:CastFailed)))
(event EventTick (DeltaSeconds)
  (if (Get|Empuje)
    (Transformation|AddActorWorldOffset :self (Game|GetPlayerPawn :PlayerIndex 0) :DeltaLocation (Math|Vector|MakeVector :X 0.0 :Y -8.0 :Z 0.0) :bSweep false :bTeleport true))
  (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|D))
    (if (not (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|B0)))
      (Set|B0 (Utilities|Array|Get(acopy) (GetOf|BP_Director|Balones :self (Get|D)) 0)))))''', 'Prueba.Events')
    p4dsl.compile_and_report(bp)
    EAL.save_loaded_asset(bp)
    if EAL.does_asset_exist('/Game/P4Tmp/L_Prueba'):
        raise RuntimeError('L_Prueba no se pudo borrar')
    EAL.duplicate_asset('/Game/Practica4/L_Practica4_VR', '/Game/P4Tmp/L_Prueba')
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/P4Tmp/L_Prueba')
    pr = EAS.spawn_actor_from_class(unreal.load_class(None, '/Game/P4Tmp/BP_Prueba.BP_Prueba_C'), unreal.Vector(0, 0, 50), unreal.Rotator(0, 0, 0))
    def cam(loc, target):
        l = unreal.Vector(*loc)
        r = unreal.MathLibrary.find_look_at_rotation(l, unreal.Vector(*target))
        a = EAS.spawn_actor_from_class(unreal.CameraActor, l, r)
        a.camera_component.set_editor_property('field_of_view', 80.0)
        return a
    pr.set_editor_property('Cam1', cam((-380, 400, 380), (330, -120, 120)))
    pr.set_editor_property('Cam2', cam((380, 170, 290), (594, 0, 330)))
    # Vista previa: mano izquierda de la plantilla con el reloj colocado igual que BP_Reloj (OffsetPos + mallas)
    import re
    _src = open(os.path.join(TOOLS, 'build_assets_p4.py'), encoding='utf-8').read()
    WS = float(re.search(r'^WATCH_SCALE = ([\d.]+)', _src, re.M).group(1))
    WZ = float(re.search(r'^WATCH_Z0 = ([\d.]+)', _src, re.M).group(1))
    rcdo = unreal.get_default_object(unreal.load_class(None, '/Game/Practica4/Blueprints/BP_Reloj.BP_Reloj_C'))
    off = rcdo.get_editor_property('OffsetPos')
    mano = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(*MANO), unreal.Rotator(0, 0, 0))
    mano.skeletal_mesh_component.set_skeletal_mesh_asset(unreal.load_asset('/Game/XRMannequins/Meshes/SKM_MannyXR_left'))
    s = WS
    for nm in ('BaseReloj', 'BotonReloj'):
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        a.static_mesh_component.set_static_mesh(unreal.load_asset(f'/Game/Practica4/Modelos/{nm}'))
        a.attach_to_actor(mano, '', unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, False)
        a.root_component.set_relative_transform(unreal.Transform(unreal.Vector(off.x, off.y, off.z - WZ * s), unreal.Rotator(0, 0, 0), unreal.Vector(s, s, s)), False, False)
    unreal.EditorLoadingAndSavingUtils.save_current_level()
    LOG.append('test OK')
    LOG.extend(p4dsl.ERRORS)


try:
    main()
except Exception:
    LOG.append(traceback.format_exc())
open(os.path.join(TOOLS, 'build_test_p4.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
