import cv2
import mediapipe as mp
import socket
import time
import math

# ===================== ⚙️ CONFIGURACIÓN TCP =====================
ESP32_IP = "10.160.163.5"   # IP del ESP32 
PORT = 8080

def conectar_esp32():
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.settimeout(2.0) 
        print("⏳ Conectando al ESP32...")
        client.connect((ESP32_IP, PORT))
        print("✅ Conectado al ESP32.")
        return client
    except Exception as e:
        print(f"❌ Error al conectar: {e}")
        return None

# ===================== ✋ CONFIGURACIÓN MEDIAPIPE =====================
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

def dist(p1, p2):
    return math.hypot(p1.x - p2.x, p1.y - p2.y)

# ===================== 🎮 LÓGICA PRINCIPAL =====================
cap = cv2.VideoCapture(2) 

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)

window_name = "Control Antigravity"
cv2.namedWindow(window_name, cv2.WND_PROP_FULLSCREEN)
cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

client = conectar_esp32()
last_code = ""

# Variables para los temporizadores de zona
current_zone = "CENTER"
zone_start_time = time.time()

# Variables de memoria para pérdida de señal
last_seen_time = 0
last_left_speed = 0
last_right_speed = 0
last_left_dir = 'I'
last_right_dir = 'D'

with mp_hands.Hands(
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    max_num_hands=1 
) as hands:
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        x_left_bound = int(w * 0.40)
        x_right_bound = int(w * 0.60)

        control_code = "I00D00" 

        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            # --- 1. DETERMINAR ZONA HORIZONTAL ---
            cx = hand_landmarks.landmark[9].x * w
            
            new_zone = "CENTER"
            if cx < x_left_bound:
                new_zone = "LEFT"
            elif cx > x_right_bound:
                new_zone = "RIGHT"
            
            if new_zone != current_zone:
                current_zone = new_zone
                zone_start_time = time.time()
            
            elapsed = time.time() - zone_start_time

            # --- 2. LÓGICA DEL PULGAR PARA ADELANTE/ATRÁS ---
            mcp_thumb = hand_landmarks.landmark[2]
            tip_thumb = hand_landmarks.landmark[4] 
            mcp_middle = hand_landmarks.landmark[9] 
            
            delta_x_thumb = tip_thumb.x - mcp_thumb.x
            delta_x_palm = mcp_middle.x - mcp_thumb.x
            
            is_forward = (delta_x_thumb * delta_x_palm) < 0

            # --- 3. CONTAR DEDOS PARA VELOCIDAD ---
            wrist = hand_landmarks.landmark[0]
            fingers_up = 0
            finger_tips = [8, 12, 16, 20] 
            finger_mcps = [5, 9, 13, 17]
            
            for tip, mcp in zip(finger_tips, finger_mcps):
                d_tip = dist(wrist, hand_landmarks.landmark[tip])
                d_mcp = dist(wrist, hand_landmarks.landmark[mcp])
                if d_tip > d_mcp * 1.3: 
                    fingers_up += 1
            
            base_speed = 0
            if fingers_up == 1: base_speed = 25
            elif fingers_up == 2: base_speed = 50
            elif fingers_up == 3: base_speed = 75
            elif fingers_up >= 4: base_speed = 99

            # --- 4. LÓGICA DE DIRECCIÓN Y RAMPAS ---
            left_speed = base_speed
            right_speed = base_speed
            
            left_dir = 'I' if is_forward else 'L'
            right_dir = 'D' if is_forward else 'R'

            if base_speed == 0:
                if current_zone == "LEFT":
                    turn_speed = 20 + int((99 - 20) * min(elapsed / 5.0, 1.0))
                    left_dir, right_dir = 'L', 'D'
                    left_speed = right_speed = turn_speed
                elif current_zone == "RIGHT":
                    turn_speed = 20 + int((99 - 20) * min(elapsed / 5.0, 1.0))
                    left_dir, right_dir = 'I', 'R'
                    left_speed = right_speed = turn_speed
                else:
                    left_speed = right_speed = 0
            else:
                # =========================================================
                # CAMBIO APLICADO: Reducción del 50% al 80% en 10 segundos
                # =========================================================
                if current_zone == "LEFT":
                    reduction_pct = 50 + int((80 - 50) * min(elapsed / 10.0, 1.0))
                    left_speed = int(base_speed * (1.0 - (reduction_pct / 100.0)))
                elif current_zone == "RIGHT":
                    reduction_pct = 50 + int((80 - 50) * min(elapsed / 10.0, 1.0))
                    right_speed = int(base_speed * (1.0 - (reduction_pct / 100.0)))
            
            left_speed = max(0, min(99, left_speed))
            right_speed = max(0, min(99, right_speed))
            
            control_code = f"{left_dir}{left_speed:02d}{right_dir}{right_speed:02d}"

            # --- Actualizar la memoria mientras vemos la mano ---
            last_seen_time = time.time()
            last_left_speed = left_speed
            last_right_speed = right_speed
            last_left_dir = left_dir
            last_right_dir = right_dir
            
        else:
            # --- LÓGICA DE PÉRDIDA DE SEÑAL ---
            current_zone = "CENTER"
            zone_start_time = time.time()
            
            time_lost = time.time() - last_seen_time

            if time_lost < 2.0:
                reduction_factor = 0.20 * (time_lost / 2.0)
                
                faded_left = int(last_left_speed * (1.0 - reduction_factor))
                faded_right = int(last_right_speed * (1.0 - reduction_factor))
                
                faded_left = max(0, min(99, faded_left))
                faded_right = max(0, min(99, faded_right))
                
                control_code = f"{last_left_dir}{faded_left:02d}{last_right_dir}{faded_right:02d}"
                
                cv2.putText(frame, "⚠️ PERDIDA DE SENAL - FRENANDO...", (30, h - 150), 
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 165, 255), 3)
            else:
                control_code = "I00D00"
                cv2.putText(frame, "🛑 SIN SENAL - MOTORES DETENIDOS", (30, h - 150), 
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)

        # ===================== 🎨 DIBUJO EN PANTALLA =====================
        cv2.line(frame, (x_left_bound, 0), (x_left_bound, h), (0, 165, 255), 2)
        cv2.line(frame, (x_right_bound, 0), (x_right_bound, h), (0, 165, 255), 2)

        font_scale = 0.8
        thickness = 2
        cv2.putText(frame, "IZQUIERDA", (30, 40), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
        cv2.putText(frame, "CENTRO", (x_left_bound + 30, 40), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
        cv2.putText(frame, "DERECHA", (x_right_bound + 30, 40), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
        
        if results.multi_hand_landmarks:
            marcha = "ADECUADA (Adelante)" if is_forward else "REVERSA (Atras)"
            color_marcha = (0, 255, 0) if is_forward else (0, 0, 255)
            cv2.putText(frame, f"MARCHA: {marcha}", (30, h - 110), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color_marcha, thickness)

            cv2.putText(frame, f"ZONA: {current_zone} | TIEMPO: {min(elapsed, 10.0):.1f}s", (30, h - 70), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), thickness)

        cv2.putText(frame, f"Comando: {control_code}", (30, h - 30), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)

        # ===================== 📡 ENVÍO DE DATOS =====================
        if control_code != last_code:
            try:
                if client:
                    client.sendall((control_code + "\n").encode())
                    last_code = control_code
                    print(f"📤 Enviado: {control_code}")
            except Exception as e:
                print(f"⚠️ Error al enviar: {e}")
                if client:
                    client.close()
                client = conectar_esp32() 

        cv2.imshow(window_name, frame)
        if cv2.waitKey(1) & 0xFF == 27: 
            break

cap.release()
cv2.destroyAllWindows()
if client:
    client.close()
print("🔚 Programa finalizado.")