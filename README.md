<<<<<<< HEAD
# Módulo de Control por Gestos (Visión Computacional y ESP32)

Este repositorio contiene el código fuente para el sistema de control remoto vehicular del proyecto **Antigravity**. El sistema permite manejar un vehículo tracción por orugas/llantas independientes mediante gestos de la mano capturados por una cámara web, enviando comandos en tiempo real a un ESP32 a través de una red WiFi (TCP/IP).

## 📁 Estructura del Proyecto

El proyecto se divide en dos archivos principales:
1. `car.ino`: Código C++ para el microcontrolador ESP32. Actúa como servidor TCP, recibe los comandos de texto y genera las señales PWM para controlar el puente H (L298N).
2. `control.py`: Script de Python que utiliza OpenCV y MediaPipe para rastrear la mano, procesar la lógica de movimiento y enviar las instrucciones al ESP32.

---

## 🛠️ PARTE 1: Configuración del Hardware (car.ino)

### Componentes Necesarios
* 1x Microcontrolador ESP32
* 1x Módulo Controlador de Motores L298N
* Motores DC (Configuración tipo tanque / llantas independientes)
* Batería de alta descarga (ej. LiPo 7.4V o 2x 18650) para evitar caídas de tensión (Brownout) al usar el WiFi.

### Diagrama de Conexiones (Pinout)

**Motor Izquierdo (Llanta 1)**
* **ENA (Velocidad):** Pin 14
* **IN1 (Dirección):** Pin 27
* **IN2 (Dirección):** Pin 26

**Motor Derecho (Llanta 2)**
* **ENB (Velocidad):** Pin 32
* **IN3 (Dirección):** Pin 25
* **IN4 (Dirección):** Pin 33

*(Nota: Asegúrate de unir los GND del ESP32, el L298N y la Batería).* 

### Preparación del Código C++
1. Abre `car.ino` en el Arduino IDE.
2. Modifica las credenciales de tu red WiFi en las siguientes líneas:
   ```cpp
   const char* ssid = "TU_RED_WIFI";
   const char* password = "TU_CONTRASEÑA";
   ```

3. Compila y sube el código al ESP32. Abre el Monitor Serie (a 921600 baudios) para verificar que se conecta al WiFi y **anota la dirección IP asignada**.

---

## 💻 PARTE 2: Configuración del Software (control.py)

### Requisitos Previos

* **Python 3.8 a 3.11** instalado en tu sistema.
* Una cámara web funcional.

### Instalación de Librerías

Abre tu terminal o consola de comandos e instala las dependencias necesarias:

```bash
pip install opencv-python mediapipe
```

### Preparación del Código Python

1. Abre `control.py` en tu editor de código preferido.
2. Reemplaza la IP por la que anotaste del Monitor Serie del ESP32:
```python
ESP32_IP = "192.168.X.X"   # IP del ESP32 
PORT = 8080                # Debe ser 8080
```

3. Verifica el índice de tu cámara. Si la cámara no abre, cambia el número en la línea correspondiente (prueba con 0, 1 o 2):
   ```python
   cap = cv2.VideoCapture(0)
   ```

---

## 🚀 Ejecución y Uso

1. Enciende el ESP32 y asegúrate de que esté conectado a la red y esperando clientes.
2. Ejecuta el script de Python:
```bash
python control.py
```
3. La interfaz se abrirá en pantalla completa. Presiona **`ESC`** en cualquier momento para salir y cerrar todo de manera segura.

### 🎮 Guía de Gestos (Control Antigravity)

* **Velocidad (Acelerar/Frenar):** Levanta de 1 a 4 dedos (índice, medio, anular, meñique) para subir de marcha (25%, 50%, 75%, 99%). Cierra el puño para detener (0%).
* **Marcha (Adelante/Reversa):**
  * Extiende el pulgar hacia afuera (separado de la palma) para ir hacia **Adelante**.
  * Pliega el pulgar hacia adentro (sobre la palma) para ir en **Reversa**.
* **Dirección (Giros):**
  * La pantalla está dividida en 3 zonas (Izquierda, Centro, Derecha).
  * En movimiento: Desplazar la mano a los lados reduce progresivamente (del 50% al 80%) la velocidad de la llanta interior para un giro suave.
  * Detenido: Desplazar la mano a los lados con el puño cerrado inicia un giro sobre su propio eje (estilo tanque).
* **⚠️ Sistema "Hombre Muerto" (Failsafe):** Si el sistema deja de detectar la mano, frenará los motores progresivamente durante 2 segundos. Si no recupera la señal en ese tiempo, cortará por completo la energía a los motores por seguridad.
=======
# car_hand
>>>>>>> aeebbeb477c1158e74e672c5d0198fdd55c7338c
