from ursina import *
import math
import winsound
from ursina.shaders import lit_with_shadows_shader

app = Ursina()

window.title = "Dummy3D Sandbox - Teite Studio Interactive"
window.borderless = False
window.color = color.light_gray

Sky(color=color.rgb(135, 206, 235))
DirectionalLight(y=20, z=20, rotation=(45, 45, 0), shadows=True)
AmbientLight(color=color.rgba(140, 140, 140, 255))

suelo = Entity(
    model='cube',
    scale=(70, 1, 70),
    texture='white_cube',
    texture_scale=(70, 70),
    color=color.dark_gray,
    collider='box',
    y=-0.5,
    shader=lit_with_shadows_shader
)

# Crear plataformas y circuito
plataformas = [
    Entity(model='cube', scale=(6, 1, 6), position=(10, 1, 10), color=color.orange, collider='box', shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(6, 2, 6), position=(20, 2, 10), color=color.orange, collider='box', shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(6, 3, 6), position=(30, 3, 10), color=color.orange, collider='box', shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(8, 1, 8), position=(-15, 1, -15), color=color.rgb(80, 160, 80), collider='box', shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(6, 2, 8), position=(-25, 2, -25), color=color.rgb(80, 160, 80), collider='box', shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(5, 4, 5), position=(0, 2, -25), color=color.rgb(160, 80, 160), collider='box', shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(4, 5, 4), position=(10, 2.5, -25), color=color.rgb(160, 80, 160), collider='box', shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(10, 0.5, 10), position=(0, 5, -25), color=color.yellow, collider='box', shader=lit_with_shadows_shader),
]

# Cajas interactivas con físicas simples
cajas = []
for pos in [(-5, 0.5, 5), (-8, 0.5, 8), (5, 0.5, -5)]:
    caja = Entity(model='cube', scale=(1.5, 1.5, 1.5), position=pos, color=color.brown, texture='brick', collider='box', shader=lit_with_shadows_shader)
    caja.velocity_y = 0
    cajas.append(caja)

# Objetos agarrables
objetos_agarrables = []
for pos in [(2, 0.5, 2), (-2, 0.5, -2), (15, 2, 10), (-25, 3, -25)]:
    obj = Entity(model='sphere', scale=0.6, position=pos, color=color.cyan, collider='box', shader=lit_with_shadows_shader)
    obj.agarrado = False
    objetos_agarrables.append(obj)

# Coleccionables
monedas = []
positions_monedas = [(10, 2.5, 10), (20, 3.5, 10), (30, 4.5, 10), (-15, 2, -15), (0, 6, -25), (25, 1, 25)]
for pos in positions_monedas:
    m = Entity(model='sphere', scale=0.8, position=pos, color=color.gold, shader=lit_with_shadows_shader)
    m.animacion_y = pos[1]
    monedas.append(m)

# Personaje Dummy Jerárquico
jugador = Entity(position=(0, 0, 0))
jugador.collider = BoxCollider(jugador, center=(0, 1, 0), size=(1, 2, 1))

torso = Entity(parent=jugador, model='cube', color=color.blue, scale=(0.8, 1.2, 0.5), y=1, shader=lit_with_shadows_shader)
cabeza = Entity(parent=torso, model='sphere', color=color.white, scale=(0.7, 0.7, 0.7), y=1, shader=lit_with_shadows_shader)

# Extremidades con pivotes
brazo_izq = Entity(parent=torso, model='cube', color=color.blue, scale=(0.3, 1, 0.3), x=-0.6, y=0.3, origin_y=0.5, shader=lit_with_shadows_shader)
brazo_der = Entity(parent=torso, model='cube', color=color.blue, scale=(0.3, 1, 0.3), x=0.6, y=0.3, origin_y=0.5, shader=lit_with_shadows_shader)
pierna_izq = Entity(parent=jugador, model='cube', color=color.black, scale=(0.3, 1, 0.3), x=-0.25, y=0.5, origin_y=0.5, shader=lit_with_shadows_shader)
pierna_der = Entity(parent=jugador, model='cube', color=color.black, scale=(0.3, 1, 0.3), x=0.25, y=0.5, origin_y=0.5, shader=lit_with_shadows_shader)

# Variables de Estado
vel_caminar = 5
vel_correr = 9.5
gravedad = 24
vel_salto = 9.5
vy = 0
en_suelo = False

objeto_en_manos = None
modo_camara = 1  # 1: Mario 64, 2: Isométrica
angulo_camara = 0
contador_monedas = 0
total_monedas = len(monedas)

# HUD
hud_objetos = Text(text=f"Objetos: {contador_monedas} / {total_monedas} | Cámara: Mario 64 (C)", position=(-0.85, 0.45), scale=1, background=True)
hud_controles = Text(text="WASD: Mover | Shift: Correr | Espacio: Saltar | E: Agarrar/Soltar | C: Cámara | ESC: Salir", position=(-0.85, -0.42), scale=0.8, background=True)
hud_firma = Text(text="Creado por Teite Studio Interactive", position=(0.4, -0.45), scale=0.8, background=True)

def update():
    global vy, en_suelo, modo_camara, angulo_camara, contador_monedas, objeto_en_manos
    
    dt = time.dt
    
    # Cambio de Cámara
    if held_keys['c'] and not getattr(update, 'c_pressed', False):
        modo_camara = 2 if modo_camara == 1 else 1
        hud_objetos.text = f"Objetos: {contador_monedas} / {total_monedas} | Cámara: {'Isométrica' if modo_camara == 2 else 'Mario 64'} (C)"
    update.c_pressed = held_keys['c']
    
    # Movimiento y Rotación
    vel_actual = vel_correr if held_keys['shift'] else vel_caminar
    move_dir = Vec3(0, 0, 0)
    
    if held_keys['w']:
        move_dir += camera.forward
    if held_keys['s']:
        move_dir -= camera.forward
    if held_keys['a']:
        move_dir -= camera.right
    if held_keys['d']:
        move_dir += camera.right
    
    move_dir.y = 0
    if move_dir.length() > 0:
        move_dir = move_dir.normalized()
        jugador.position += move_dir * vel_actual * dt
        target_rotation = math.degrees(math.atan2(move_dir.x, move_dir.z))
        jugador.rotation_y = lerp(jugador.rotation_y, target_rotation, 15 * dt)
        
        # Animación procedural de extremidades
        t = time.time() * (15 if held_keys['shift'] else 10)
        if objeto_en_manos:
            brazo_izq.rotation_x = -90
            brazo_der.rotation_x = -90
            pierna_izq.rotation_x = math.sin(t) * 40
            pierna_der.rotation_x = -math.sin(t) * 40
        else:
            brazo_izq.rotation_x = math.sin(t) * 30
            brazo_der.rotation_x = -math.sin(t) * 30
            pierna_izq.rotation_x = math.sin(t) * 40
            pierna_der.rotation_x = -math.sin(t) * 40
    else:
        if objeto_en_manos:
            brazo_izq.rotation_x = -90
            brazo_der.rotation_x = -90
        else:
            brazo_izq.rotation_x = lerp(brazo_izq.rotation_x, 0, 10 * dt)
            brazo_der.rotation_x = lerp(brazo_der.rotation_x, 0, 10 * dt)
        pierna_izq.rotation_x = lerp(pierna_izq.rotation_x, 0, 10 * dt)
        pierna_der.rotation_x = lerp(pierna_der.rotation_x, 0, 10 * dt)

    # Gravedad y Saltos
    ray = raycast(jugador.position + Vec3(0, 0.1, 0), Vec3(0, -1, 0), distance=0.2, ignore=[jugador])
    if ray.hit:
        en_suelo = True
        if vy < 0:
            vy = 0
        jugador.y = ray.world_point.y
    else:
        en_suelo = False
        vy -= gravedad * dt

    if held_keys['space'] and en_suelo:
        vy = vel_salto
        en_suelo = False

    jugador.y += vy * dt

    # Físicas de Cajas
    for caja in cajas:
        caja_ray = raycast(caja.position + Vec3(0, 0.5, 0), Vec3(0, -1, 0), distance=0.6, ignore=[caja])
        if not caja_ray.hit:
            caja.velocity_y -= gravedad * dt
        else:
            caja.velocity_y = 0
            caja.y = caja_ray.world_point.y + 0.75
        caja.y += caja.velocity_y * dt
        
        # Empuje de caja
        if distance(jugador.position, caja.position) < 1.3:
            push_dir = (caja.position - jugador.position)
            push_dir.y = 0
            caja.position += push_dir.normalized() * (vel_actual * 0.5) * dt

    # Mecánica de Agarrar / Soltar (Tecla E)
    if held_keys['e'] and not getattr(update, 'e_pressed', False):
        if objeto_en_manos:
            objeto_en_manos.agarrado = False
            objeto_en_manos.parent = scene
            objeto_en_manos.position = jugador.position + jugador.forward * 1.5 + Vec3(0, 0.5, 0)
            objeto_en_manos = None
        else:
            for obj in objetos_agarrables:
                if distance(jugador.position, obj.position) < 2.0:
                    objeto_en_manos = obj
                    obj.agarrado = True
                    obj.parent = jugador
                    obj.position = Vec3(0, 1.2, 1.0)
                    break
    update.e_pressed = held_keys['e']

    if objeto_en_manos:
        objeto_en_manos.position = Vec3(0, 1.2, 1.0)

    # Coleccionables
    for m in monedas:
        m.rotation_y += 100 * dt
        m.y = m.animacion_y + math.sin(time.time() * 3) * 0.2
        if distance(jugador.position + Vec3(0, 1, 0), m.position) < 1.2:
            try:
                winsound.Beep(900, 120)
            except:
                pass
            destroy(m)
            monedas.remove(m)
            contador_monedas += 1
            hud_objetos.text = f"Objetos: {contador_monedas} / {total_monedas} | Cámara: {'Isométrica' if modo_camara == 2 else 'Mario 64'} (C)"
            break

    # Control de Cámaras con horizonte nivelado (rotation_z = 0)
    if modo_camara == 1:
        if held_keys['left arrow']:
            angulo_camara -= 90 * dt
        if held_keys['right arrow']:
            angulo_camara += 90 * dt
        angulo_camara += mouse.velocity[0] * 40
        
        rad = math.radians(angulo_camara)
        distancia = 10
        altura = 4
        target_cam_pos = jugador.position + Vec3(-math.sin(rad) * distancia, altura, -math.cos(rad) * distancia)
        camera.position = lerp(camera.position, target_cam_pos, 10 * dt)
        camera.look_at(jugador.position + Vec3(0, 1, 0))
    else:
        target_cam_pos = jugador.position + Vec3(0, 16, -14)
        camera.position = lerp(camera.position, target_cam_pos, 8 * dt)
        camera.look_at(jugador.position)

    camera.rotation_z = 0

    if held_keys['escape']:
        application.quit()

app.run()
