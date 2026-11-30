"""Versión de escritorio (PC) de la Canasta del Tiempo, para probar la lógica sin gafas.

Crea:
  - BP_PawnPC   personaje con cámara: WASD + ratón, clic izq. coger / mantener y soltar para lanzar,
                clic dcho. dejar caer, R pulsar el reloj. Tiene dos componentes con los nombres de las manos
                de la plantilla VR ("HandLeft" y "MotionControllerRightGrip"), así el reloj y los iconos de
                ayuda se enganchan solos, igual que en VR.
  - BP_ModoPC   GameMode cuyo pawn por defecto es BP_PawnPC.
  - L_Practica4_PC  copia de L_Practica4_VR con BP_ModoPC como GameMode.

Ejecutar DESPUÉS de build_assets_p4.py y build_level_p4.py.
"""
import os
import sys
import traceback

import unreal

os.environ['P4_SOLO_HELPERS'] = '1'
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import build_assets_p4 as A  # noqa: E402
import p4dsl  # noqa: E402

LOG = A.LOG
LOG.clear()
W = p4dsl.write
NIVEL_VR = '/Game/Practica4/L_Practica4_VR'
NIVEL_PC = '/Game/Practica4/L_Practica4_PC'
for n in ('BP_Director', 'BP_Balon', 'BP_Reloj'):
    p4dsl.CLASSES[n] = A.cls_path(n)

PC = '(Game|GetPlayerController :PlayerIndex 0)'


def key(fn, k):
    return f'(Fn|/Script/Engine.PlayerController:{fn} :self {PC} :Key "{k}")'


def eje(pos, neg):
    """+1 / -1 / 0 según dos teclas."""
    return (f'(- (Fn|/Script/Engine.KismetMathLibrary:SelectFloat :A 1.0 :B 0.0 :bPickA {key("IsInputKeyDown", pos)}) '
            f'(Fn|/Script/Engine.KismetMathLibrary:SelectFloat :A 1.0 :B 0.0 :bPickA {key("IsInputKeyDown", neg)}))')


def build_pawn():
    A.limpiar_pc()
    bp = A.new_bp('BP_PawnPC', unreal.Character)
    A.compile_bp(bp)
    hs = A.handles(bp)
    caps = next((h for h in hs if A.comp_obj(h) and 'CollisionCylinder' in A.comp_obj(h).get_name()), hs[0])
    A.log('padre camara:', A.comp_obj(caps).get_name() if A.comp_obj(caps) else '?')
    hcam, cam = A.add_comp(bp, 'Camara', unreal.CameraComponent, caps,
                           {'relative_location': unreal.Vector(0, 0, 64), 'use_pawn_control_rotation': True,
                            'field_of_view': 90.0})
    # "Manos" delante de la cámara. HandLeft gira 90° para que la esfera del reloj mire a la cámara.
    A.add_comp(bp, 'MotionControllerRightGrip', unreal.SceneComponent, hcam,
               {'relative_location': unreal.Vector(75, 40, -30)})
    A.add_comp(bp, 'HandLeft', unreal.SceneComponent, hcam,
               {'relative_location': unreal.Vector(70, -38, -30), 'relative_rotation': unreal.Rotator(pitch=90, yaw=0, roll=0)})
    A.ovar(bp, 'Director', A.cls_path('BP_Director'))
    A.ovar(bp, 'Bola', A.cls_path('BP_Balon'))
    for v, t in [('Tiene', 'bool'), ('Cargando', 'bool'), ('Carga', 'float')]:
        A.var(bp, v, t)
    A.fn(bp, 'Mover')
    A.fn(bp, 'Acciones', [('DT', 'float')])
    A.fn(bp, 'Coger')
    A.fn(bp, 'Agarrar', [('B', A.cls_path('BP_Balon'))])
    A.fn(bp, 'Lanzar', [('Fuerza', 'float')])
    A.compile_bp(bp)

    W(A.graph(bp, 'Mover'), f'''
(fn Mover ()
  (bind (dx dy) (Fn|/Script/Engine.PlayerController:GetInputMouseDelta :self {PC}))
  (Fn|/Script/Engine.Pawn:AddControllerYawInput :self self :Val dx)
  (Fn|/Script/Engine.Pawn:AddControllerPitchInput :self self :Val (* dy -1.0))
  (Fn|/Script/Engine.Pawn:AddMovementInput :self self :WorldDirection (Fn|/Script/Engine.Actor:GetActorForwardVector :self self) :ScaleValue {eje("W", "S")} :bForce false)
  (Fn|/Script/Engine.Pawn:AddMovementInput :self self :WorldDirection (Fn|/Script/Engine.Actor:GetActorRightVector :self self) :ScaleValue {eje("D", "A")} :bForce false))''', 'PC.Mover')

    W(A.graph(bp, 'Agarrar'), '''
(fn Agarrar (B)
  (Set|Bola B)
  (Set|Tiene true)
  (bind e (GetOf|BP_Balon|Esfera :self B))
  (Physics|SetSimulatePhysics :self e :bSimulate false)
  (Fn|/Script/Engine.PrimitiveComponent:SetCollisionEnabled :self e :NewType "NoCollision")
  (Transformation|AttachActorToComponent :self B :Parent (Get|MotionControllerRightGrip) :LocationRule "SnapToTarget" :RotationRule "KeepWorld" :ScaleRule "KeepWorld" :bWeldSimulatedBodies false))''', 'PC.Agarrar')

    # Coge el primer balón a menos de 2,5 m que esté más o menos en el centro de la vista
    W(A.graph(bp, 'Coger'), '''
(fn Coger ()
  (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|Director))
    (bind cl (Transformation|GetWorldLocation :self (Get|Camara)))
    (bind fw (Fn|/Script/Engine.SceneComponent:GetForwardVector :self (Get|Camara)))
    (for b (GetOf|BP_Director|Balones :self (Get|Director))
      (if (not (Get|Tiene))
        (bind dv (- (Transformation|GetActorLocation :self b) cl))
        (if (and (< (Math|Vector|VectorLength :A dv) 250.0)
                 (> (Fn|/Script/Engine.KismetMathLibrary:Dot_VectorVector :A (Fn|/Script/Engine.KismetMathLibrary:Normal :A dv :Tolerance 0.0001) :B fw) 0.85))
          (Call|Agarrar :B b))))))''', 'PC.Coger')

    # El balón calcula su lanzamiento al detectar que ya no está enganchado: se le deja preparada la velocidad
    W(A.graph(bp, 'Lanzar'), f'''
(fn Lanzar (Fuerza)
  (if (Get|Tiene)
    (bind b (Get|Bola))
    (bind fw (Fn|/Script/Engine.SceneComponent:GetForwardVector :self (Get|Camara)))
    (bind dir (Fn|/Script/Engine.KismetMathLibrary:Normal :A (+ fw {A.vec(0.0, 0.0, 0.18)}) :Tolerance 0.0001))
    (SetOf|BP_Balon|Vel :self b :Vel (* dir (/ Fuerza (GetOf|BP_Balon|Factor :self b))))
    (Fn|/Script/Engine.PrimitiveComponent:SetCollisionEnabled :self (GetOf|BP_Balon|Esfera :self b) :NewType "QueryAndPhysics")
    (Transformation|DetachFromActor :self b :LocationRule "KeepWorld" :RotationRule "KeepWorld" :ScaleRule "KeepWorld")
    (Set|Tiene false)
    (Set|Cargando false)))''', 'PC.Lanzar')

    W(A.graph(bp, 'Acciones'), f'''
(fn Acciones (DT)
  (if {key("WasInputKeyJustPressed", "LeftMouseButton")}
    (if (Get|Tiene)
      (Set|Cargando true)
      (Set|Carga 0.0)
      (else (Call|Coger))))
  (if (and (Get|Cargando) {key("IsInputKeyDown", "LeftMouseButton")})
    (Set|Carga (Math|Float|Min(Float) :A (+ (Get|Carga) DT) :B 1.2)))
  (if (and (Get|Cargando) {key("WasInputKeyJustReleased", "LeftMouseButton")})
    (Call|Lanzar :Fuerza (+ 450.0 (* (Get|Carga) 750.0))))
  (if (and (Get|Tiene) {key("WasInputKeyJustPressed", "RightMouseButton")})
    (Call|Lanzar :Fuerza 0.0))
  (if {key("WasInputKeyJustPressed", "R")}
    (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|Director))
      (CallOf|BP_Reloj|Pulsar :self (GetOf|BP_Director|Reloj :self (Get|Director))))))''', 'PC.Acciones')

    W(A.graph(bp, 'EventGraph'), '''
(event EventBeginPlay
  (Development|PrintString :InString "R: pulsar el reloj (rebobinar 15 s)" :bPrintToScreen true :bPrintToLog false :TextColor (Utilities|Struct|MakeLinearColor :R 1.0 :G 0.85 :B 0.2 :A 1.0) :Duration 100000.0 :Key "c3")
  (Development|PrintString :InString "Clic izq: coger  |  mantener y soltar: lanzar (mas tiempo = mas fuerza)  |  Clic dcho: soltar" :bPrintToScreen true :bPrintToLog false :TextColor (Utilities|Struct|MakeLinearColor :R 1.0 :G 0.85 :B 0.2 :A 1.0) :Duration 100000.0 :Key "c2")
  (Development|PrintString :InString "WASD: moverse  |  Raton: mirar" :bPrintToScreen true :bPrintToLog false :TextColor (Utilities|Struct|MakeLinearColor :R 1.0 :G 0.85 :B 0.2 :A 1.0) :Duration 100000.0 :Key "c1")  (bind dd (CastTo|BP_Director :Object (Actor|GetActorOfClass :ActorClass "/Game/Practica4/Blueprints/BP_Director.BP_Director_C"))
    (:then (Set|Director dd))
    (:CastFailed)))
(event EventTick (DeltaSeconds)
  (Call|Mover)
  (Call|Acciones :DT DeltaSeconds))''', 'PC.Events')
    p4dsl.compile_and_report(bp)
    cdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
    try:
        cdo.get_editor_property('character_movement').set_editor_property('max_walk_speed', 350.0)
    except Exception as e:  # noqa
        A.log('walk speed', e)
    A.EAL.save_loaded_asset(bp)

    gm = A.new_bp('BP_ModoPC', unreal.GameModeBase)
    A.compile_bp(gm)
    gcdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(gm))
    gcdo.set_editor_property('default_pawn_class', unreal.BlueprintEditorLibrary.generated_class(bp))
    A.compile_bp(gm)
    A.EAL.save_loaded_asset(gm)
    A.log('pawn y modo OK')
    return gm


def build_level(gm):
    if A.EAL.does_asset_exist(NIVEL_PC):
        A.EAL.delete_asset(NIVEL_PC)
    A.EAL.duplicate_asset(NIVEL_VR, NIVEL_PC)
    unreal.EditorLoadingAndSavingUtils.load_map(NIVEL_PC)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property('default_game_mode', unreal.BlueprintEditorLibrary.generated_class(gm))
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_class().get_name() == 'BP_Director_C':
            a.set_editor_property('NivelSiguiente', 'L_Practica4_PC')
    unreal.EditorLoadingAndSavingUtils.save_current_level()
    A.log('nivel PC guardado')


try:
    build_level(build_pawn())
except Exception:
    A.log(traceback.format_exc())
A.log('==== ERRORES DSL/COMPILACION:', len(p4dsl.ERRORS))
for e in p4dsl.ERRORS:
    A.log(e)
open(os.path.join(TOOLS, 'build_pc_p4.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
