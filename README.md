PRÁCTICA 4 - CANASTA DEL TIEMPO

Mini-juego de realidad virtual hecho en Unreal Engine 5.8 con la plantilla Virtual Reality y el Meta XR Plugin. La idea es practicar las mecánicas básicas de VR (agarrar, lanzar, teletransportarse y pulsar) encestando en una canasta, usando un reloj en la muñeca izquierda que rebobina el tiempo 15 segundos para recuperar balones y tiros fallados.

- Mapa principal: Content/Practica4/L_Practica4_VR
- Probar con simulador: Ejecutar LanzarConSimulador.bat y darle a Play -> VR Preview.
- Probar sin gafas (PC): Ejecutar JugarPC.bat (abre el mapa L_Practica4_PC).


CONTROLES

En Realidad Virtual (Mandos)
- Agarrar balón: Mantener pulsado GRIP (botón lateral) o el gatillo acercando la mano al balón.
- Lanzar balón: Soltar el GRIP o el gatillo mientras mueves el brazo para darle impulso.
- Teletransportarse: Empujar el stick derecho hacia delante, apuntar al suelo (zona de triple o salida) y soltar.
- Girar: Mover el stick izquierdo hacia los lados (giro por pasos para evitar mareos).
- Rebobinar 15 segundos: Tocar con la mano derecha el botón del reloj que llevas en la muñeca izquierda.
- Menú de pausa: Botón Y (mando izquierdo) o botón B (mando derecho).

En Simulador (Meta XR Simulator)
Si abres el proyecto con LanzarConSimulador.bat para probar con teclado y ratón:
- WASD: Mueve la posición de la cabeza.
- Clic derecho + Ratón: Girar la vista.
- Mandos: Los botones de agarre y sticks se controlan con las teclas que vienen configuradas en el menú del simulador (Inputs -> Input Controls -> View Binding Details). Como con el ratón no se puede dar impulso real al brazo, al soltar un balón despacio el juego aplica una pequeña ayuda hacia donde miras.

Versión de Escritorio (PC)
Si abres JugarPC.bat para probar el juego sin gafas ni simulador:
- Moverse: W, A, S, D
- Mirar: Ratón
- Coger balón: Clic izquierdo mirando de cerca al balón
- Lanzar balón: Mantener y soltar clic izquierdo (cuanto más tiempo mantienes, más fuerte sale)
- Soltar balón sin lanzar: Clic derecho
- Rebobinar 15 segundos: Tecla R


DE DÓNDE SE HAN SACADO LOS RECURSOS

Todos los elementos del proyecto son propios o vienen incluidos por defecto en el motor y el plugin oficial. No se ha descargado ningún asset de terceros:

- Modelos 3D (canasta, balón, base y botón del reloj): Modelados desde cero en Blender para la práctica e importados en Content/Practica4/Modelos.
- Efectos de sonido: Creados mediante un script propio en Python y guardados en Content/Practica4/Sonidos.
- Materiales e interfaz: Creados directamente dentro de Unreal Engine (Content/Practica4/Materiales y UI).
- Escenario base y manos VR: Sacados de la plantilla oficial Virtual Reality de Unreal Engine 5.8 (XRFramework, XRMannequins, LevelPrototyping) y las formas básicas del motor (/Engine/BasicShapes).
- Soporte VR: Meta XR Plugin oficial de Meta para Unreal Engine.
