#include <WiFi.h>

// ====================== CONFIGURACIÓN WiFi ======================
const char* ssid = "Redmi 10A";
const char* password = "00000000";

WiFiServer server(8080); // Puerto TCP

// ====================== CONFIGURACIÓN PINES ======================
// Motor izquierdo (Motor A - Llanta 1)
#define ENA_PIN_1 14 // Enable A (PWM) 
#define IN1_PIN_1 27 // Entrada 1      
#define IN2_PIN_1 26 // Entrada 2      

// Motor derecho (Motor B - Llanta 2)
#define ENA_PIN_2 32 // Enable B (PWM) 
#define IN3_PIN_2 25 // Entrada 3      
#define IN4_PIN_2 33 // Entrada 4      

// ====================== DECLARACIÓN DE FUNCIONES ======================
void conectarWiFi();
void setupPWM();
void runMotor(int motor, int speed);
void procesarComando(String command);

// ====================== FUNCIONES WiFi ======================
void conectarWiFi() {
  Serial.begin(921600);
  delay(100);
  
  Serial.print("Conectando a WiFi...");
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\n✅ Conectado a WiFi");
  Serial.print("IP del ESP32: ");
  Serial.println(WiFi.localIP());
  Serial.print("RSSI: ");
  Serial.print(WiFi.RSSI());
  Serial.println(" dBm");
}

// ====================== PWM CONFIGURACIÓN ======================
void setupPWM() {
  pinMode(ENA_PIN_1, OUTPUT);
  pinMode(ENA_PIN_2, OUTPUT);
  
  analogWriteResolution(ENA_PIN_1, 8); // 8 bits para ENA_PIN_1 (0-255)
  analogWriteResolution(ENA_PIN_2, 8); // 8 bits para ENA_PIN_2 (0-255)
  
  Serial.println("✅ PWM configurado correctamente.");
}

// ====================== CONFIGURACIÓN ======================
void setup() {
  pinMode(IN1_PIN_1, OUTPUT);
  pinMode(IN2_PIN_1, OUTPUT);
  pinMode(IN3_PIN_2, OUTPUT);
  pinMode(IN4_PIN_2, OUTPUT);

  setupPWM();      
  conectarWiFi();  
  server.begin();  
  Serial.println("✅ Servidor TCP iniciado. Esperando clientes...");
}

// ====================== LOOP PRINCIPAL ======================
void loop() {
  WiFiClient client = server.available();
  if (client) {
    Serial.println("📡 Cliente conectado!");
    while (client.connected()) {
      if (client.available()) {
        String comando = client.readStringUntil('\n');
        comando.trim();
        Serial.print("📥 Comando recibido: ");
        Serial.println(comando);

        procesarComando(comando);
      }
    }
    // Detener motores al desconectarse el cliente
    runMotor(1, 0); 
    runMotor(2, 0); 
    Serial.println("❌ Cliente desconectado. Motores detenidos.");
  }
}

// ====================== CONTROL DE MOTORES ======================
// Recibe un valor de -255 a 255. Positivo = Adelante, Negativo = Atrás
void runMotor(int motor, int speed) {
  int absSpeed = abs(speed);
  bool direction = speed >= 0; 
  absSpeed = min(255, absSpeed);

  if (motor == 1) { // Motor izquierdo
    analogWrite(ENA_PIN_1, absSpeed); 
    digitalWrite(IN1_PIN_1, direction ? HIGH : LOW);
    digitalWrite(IN2_PIN_1, direction ? LOW : HIGH);
  } 
  else if (motor == 2) { // Motor derecho
    analogWrite(ENA_PIN_2, absSpeed); 
    digitalWrite(IN3_PIN_2, direction ? HIGH : LOW);
    digitalWrite(IN4_PIN_2, direction ? LOW : HIGH);
  }
}

// ====================== LÓGICA DE PROCESAMIENTO ======================
void procesarComando(String command) {
  // Comando completo de 6 caracteres (Ej: I99D99, L50R50, I99R99)
  if (command.length() == 6) {
    char leftDir = command.charAt(0);               // I o L
    int leftSpeed = command.substring(1, 3).toInt();  // 00 a 99
    
    char rightDir = command.charAt(3);              // D o R
    int rightSpeed = command.substring(4, 6).toInt(); // 00 a 99

    // Validar que las letras sean las correctas
    if ((leftDir == 'I' || leftDir == 'L') && (rightDir == 'D' || rightDir == 'R')) {
      
      // Asegurar que la velocidad esté entre 0 y 99
      leftSpeed = constrain(leftSpeed, 0, 99);
      rightSpeed = constrain(rightSpeed, 0, 99);

      // Mapear de 0-99 a 0-255 para el PWM
      int pwmLeft = map(leftSpeed, 0, 99, 0, 255);
      int pwmRight = map(rightSpeed, 0, 99, 0, 255);

      // Si la dirección es hacia atrás (L para izq, R para der), invertimos el valor
      if (leftDir == 'L') {
        pwmLeft = -pwmLeft;
      }
      if (rightDir == 'R') {
        pwmRight = -pwmRight;
      }

      // Enviar las velocidades directamente a los motores
      runMotor(1, pwmLeft);
      runMotor(2, pwmRight);

      Serial.print("🎯 Motores -> Izq: "); Serial.print(pwmLeft);
      Serial.print(" | Der: "); Serial.println(pwmRight);
    } 
    else {
      Serial.println("⚠️ Letras de comando inválidas. Usa I/L y D/R.");
    }
  } 
  // Comando de parada de emergencia
  else if (command.equals("STOP")) {
    runMotor(1, 0); 
    runMotor(2, 0); 
    Serial.println("🛑 STOP forzado.");
  }
  else {
    Serial.println("⚠️ Comando inválido o longitud incorrecta.");
  }
}