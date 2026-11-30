"""Prueba automática de la versión PC: coger, apuntar y lanzar, reloj (R) y captura desde la vista del jugador.
Todo va a /Game/P4Tmp (no forma parte de la entrega)."""
import os
import sys
import traceback

import unreal

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import p4dsl  # noqa: E402
from p4dsl import BT  # noqa: E402

LOG = []
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for n in ('BP_Director', 'BP_Balon', 'BP_Reloj', 'BP_PawnPC'):
    p4dsl.CLASSES[n] = f'/Game/Practica4/Blueprints/{n}.{n}_C'
PCN = '(Game|GetPlayerController :PlayerIndex 0)'


def main():
    for p in ('/Game/P4Tmp/L_PruebaPC', '/Game/P4Tmp/BP_PruebaPC'):
        if EAL.does_asset_exist(p):
            EAL.delete_asset(p)
    bp = BT.create('/Game/P4Tmp', 'BP_PruebaPC', unreal.Actor.static_class())
    BT.add_object_variable(bp, 'D', unreal.load_class(None, p4dsl.CLASSES['BP_Director']))
    BT.add_object_variable(bp, 'B0', unreal.load_class(None, p4dsl.CLASSES['BP_Balon']))
    BT.add_object_variable(bp, 'P', unreal.load_class(None, p4dsl.CLASSES['BP_PawnPC']))
    for f in ('Paso1', 'Paso2', 'Paso3', 'Paso4', 'Paso5', 'Disparo', 'Salir', 'Velo'):
        BT.add_function_graph(bp, f)
    BT.add_function_graph(bp, 'Log')
    BT.add_function_param(BT.get_graph(bp, 'Log'), 'Etiqueta', 'string', True)
    BT.compile_blueprint(bp)
    W = p4dsl.write
    W(BT.get_graph(bp, 'Log'), '''
(fn Log (Etiqueta)
  (bind s1 (Utilities|String|Append :A Etiqueta :B " puntos="))
  (bind s2 (Utilities|String|Append :A s1 :B (Utilities|String|ToString(Integer) :InInt (GetOf|BP_Director|Puntos :self (Get|D)))))
  (bind s3 (Utilities|String|Append :A s2 :B " tiros="))
  (bind s4 (Utilities|String|Append :A s3 :B (Utilities|String|ToString(Integer) :InInt (GetOf|BP_Director|Tiros :self (Get|D)))))
  (bind s5 (Utilities|String|Append :A s4 :B " tiene="))
  (bind s6 (Utilities|String|Append :A s5 :B (Utilities|String|ToString(Boolean) :InBool (GetOf|BP_PawnPC|Tiene :self (Get|P)))))
  (bind s7 (Utilities|String|Append :A s6 :B " balon="))
  (bind s8 (Utilities|String|Append :A s7 :B (Utilities|String|ToString(Vector) :InVec (Transformation|GetActorLocation :self (Get|B0)))))
  (bind s9 (Utilities|String|Append :A s8 :B " pawn="))
  (bind s10 (Utilities|String|Append :A s9 :B (Utilities|String|ToString(Vector) :InVec (Transformation|GetActorLocation :self (Get|P)))))
  (Development|PrintString :InString (Utilities|String|Append :A "P4PC " :B s10) :bPrintToScreen false :bPrintToLog true))''', 'PruebaPC.Log')
    W(BT.get_graph(bp, 'Paso1'), '''
(fn Paso1 ()
  (Call|Log :Etiqueta "INICIO")
  (CallOf|BP_PawnPC|Agarrar :self (Get|P) :B (Get|B0))
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso2" :Time 1.0 :bLooping false))''', 'PruebaPC.Paso1')
    W(BT.get_graph(bp, 'Paso2'), f'''
(fn Paso2 ()
  (Call|Log :Etiqueta "AGARRADO")
  (bind cam (Camera|GetCameraLocation :self (Game|GetPlayerCameraManager :PlayerIndex 0)))
  (Fn|/Script/Engine.Controller:SetControlRotation :self {PCN} :NewRotation (Fn|/Script/Engine.KismetMathLibrary:FindLookAtRotation :Start cam :Target (GetOf|BP_Director|Aro :self (Get|D))))
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Disparo" :Time 0.3 :bLooping false)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso3" :Time 1.0 :bLooping false))''', 'PruebaPC.Paso2')
    W(BT.get_graph(bp, 'Paso3'), '''
(fn Paso3 ()
  (CallOf|BP_PawnPC|Lanzar :self (Get|P) :Fuerza 900.0)
  (Call|Log :Etiqueta "LANZADO")
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Velo" :Time 0.05 :bLooping true)
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso4" :Time 3.0 :bLooping false))''', 'PruebaPC.Paso3')
    W(BT.get_graph(bp, 'Paso4'), '''
(fn Paso4 ()
  (Utilities|Time|ClearTimerbyFunctionName :Object self :FunctionName "Velo")
  (Call|Log :Etiqueta "TRAS_LANZAR")
  (CallOf|BP_Reloj|Pulsar :self (GetOf|BP_Director|Reloj :self (Get|D)))
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso5" :Time 2.5 :bLooping false))''', 'PruebaPC.Paso4')
    W(BT.get_graph(bp, 'Paso5'), '''
(fn Paso5 ()
  (Call|Log :Etiqueta "TRAS_RELOJ")
  (Development|ExecuteConsoleCommand :Command "HighResShot 1600x900")
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Salir" :Time 1.5 :bLooping false))''', 'PruebaPC.Paso5')
    W(BT.get_graph(bp, 'Velo'), '''
(fn Velo ()
  (Development|PrintString :InString (Utilities|String|Append :A "P4PC VEL " :B (Utilities|String|ToString(Vector) :InVec (Physics|GetPhysicsLinearVelocity :self (GetOf|BP_Balon|Esfera :self (Get|B0))))) :bPrintToScreen false :bPrintToLog true)
  (Development|PrintString :InString (Utilities|String|Append :A "P4PC VELVAR " :B (Utilities|String|ToString(Vector) :InVec (GetOf|BP_Balon|Vel :self (Get|B0)))) :bPrintToScreen false :bPrintToLog true))''', 'PruebaPC.Velo')
    W(BT.get_graph(bp, 'Disparo'), '''
(fn Disparo ()
  (Development|ExecuteConsoleCommand :Command "HighResShot 1600x900"))''', 'PruebaPC.Disparo')
    W(BT.get_graph(bp, 'Salir'), f'''
(fn Salir ()
  (Game|QuitGame :SpecificPlayer {PCN} :QuitPreference "Quit" :bIgnorePlatformRestrictions true))''', 'PruebaPC.Salir')
    W(BT.get_graph(bp, 'EventGraph'), '''
(event EventBeginPlay
  (Utilities|Time|SetTimerbyFunctionName :Object self :FunctionName "Paso1" :Time 2.5 :bLooping false)
  (bind dd (CastTo|BP_Director :Object (Actor|GetActorOfClass :ActorClass "/Game/Practica4/Blueprints/BP_Director.BP_Director_C"))
    (:then (Set|D dd))
    (:CastFailed)))
(event EventTick (DeltaSeconds)
  (if (not (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|P)))
    (bind pp (CastTo|BP_PawnPC :Object (Game|GetPlayerPawn :PlayerIndex 0))
      (:then (Set|P pp))
      (:CastFailed)))
  (if (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|D))
    (if (not (Fn|/Script/Engine.KismetSystemLibrary:IsValid :Object (Get|B0)))
      (Set|B0 (Utilities|Array|Get(acopy) (GetOf|BP_Director|Balones :self (Get|D)) 0)))))''', 'PruebaPC.Events')
    p4dsl.compile_and_report(bp)
    EAL.save_loaded_asset(bp)
    EAL.duplicate_asset('/Game/Practica4/L_Practica4_PC', '/Game/P4Tmp/L_PruebaPC')
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/P4Tmp/L_PruebaPC')
    EAS.spawn_actor_from_class(unreal.load_class(None, '/Game/P4Tmp/BP_PruebaPC.BP_PruebaPC_C'), unreal.Vector(0, 0, 50), unreal.Rotator(0, 0, 0))
    unreal.EditorLoadingAndSavingUtils.save_current_level()
    LOG.append('testpc OK')
    LOG.extend(p4dsl.ERRORS)


try:
    main()
except Exception:
    LOG.append(traceback.format_exc())
open(os.path.join(TOOLS, 'build_testpc_p4.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
