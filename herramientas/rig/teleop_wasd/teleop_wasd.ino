/*
  teleop_wasd.ino — UN ESP: marcha por el nodo 2 falso (CAN) + timón emulado con lazo cerrado. 23-nov-2026.
  Se maneja con teleop_wasd.py (W/S marcha, A/D timón). maje PARADO EN EL PEDAL REAL: el pedal es el paro.

  Junta, sin cambiar su lógica:
    · herramientas/can/banco_imitador/multipiloto_campo/multipiloto_campo.ino  (nodo 2 falso; movió el equipo 21-nov)
    · herramientas/emulador_timon/timon_lazo/timon_lazo.ino                     (la rueda llegó a todo, 23-nov)
  Funciones (campo/2026-11-23/resultados.md): joystick X (b1) = MARCHA · joystick Y (b0) = ELEVACIÓN
  (adelante = uñas abajo, atrás = uñas arriba) · palanca trasera (b2) = PANTÓGRAFO · N/S = desplazador
  izquierda/derecha · W/E = inclinación puntas arriba/abajo · pito.

  ARRANQUE: LISTEN_ONLY, no manda ni un bit. 'A' (con la llave en OFF) lo arma: modo normal, espera el boot-up
  del grupo y se presenta como nodo 2. El timón funciona desde el arranque (no es CAN; solo lee el 0x184).

  SERIE 115200. La ventana manda cada 50 ms una línea que es mando y latido a la vez:
    L m=<-255..255> y=<-255..255> p=<-255..255> b=<0..15> h=<0|1> r=<grados|->
      m  marcha: + = joystick a la DERECHA (b4 0x02, hacia las uñas), - = IZQUIERDA (b4 0x04)
      y  elevación: + = joystick ADELANTE (b4 0x08, uñas ABAJO), - = ATRÁS (b4 0x10, uñas ARRIBA)
      p  pantógrafo: + = palanca ADELANTE (b4 0x40), - = ATRÁS (b4 0x20)
      b  botones de arriba, bits de b5: 8 N (desplazador izq) · 4 S (der) · 2 E (puntas abajo) · 1 W (puntas arriba)
      h  pito (b4 0x01)
      r  objetivo de la rueda en grados (lazo cerrado con el 0x184), o '-' = sin objetivo (volante quieto)
      e  (04-dic) pedido del PEDAL emulado: 1 = pisar, 0 o sin el campo = suelto
    A   armar el CAN          X   silencio: vuelve a LISTEN_ONLY, 182 a cero, timón quieto, pedal DISPARADO
    S   invertir el sentido del timón
    R   (04-dic) rearmar el pedal: DISPARADO -> SUELTO (paro OK, latido vivo, e=0)
  WATCHDOG 200 ms sin línea L: 0x182 a CERO, volante quieto (la rueda se queda donde está) y pedal DISPARADO.
  PEDAL (04-dic): GPIO27 a los relés del pedal doble, GPIO35 el paro. Ver el bloque «pedal» abajo.
  Cada 100 ms:  T can=<estado> arm=<0|1> m=<n> ang=<g> obj=<g|-> gps=<n> tim=<estado> hz184=<n> tec=<n> rec=<n>
                ... pie=<DISPARADO|SUELTO|PISADO> paro=<mV>
*/
#include <math.h>
#include "driver/twai.h"

#define PIN_TX GPIO_NUM_22
#define PIN_RX GPIO_NUM_21

// ================= nodo 2 falso (multipiloto_campo) =================
const uint8_t  NODO = 2;
const uint32_t PERIODO_HB_MS = 100, RETARDO_BOOT = 800, PLAN_B_MS = 15000, WATCHDOG_MS = 200;
enum Estado { SIN_BOOT, PREOP, OPERACIONAL, PARADO };
Estado estado = SIN_BOOT;
bool armado = false;
uint32_t tGrupo = 0, tPrimeraTrama = 0, thb = 0, enviadas = 0;
uint8_t b0 = 0, b1 = 0, b2 = 0, b4 = 0, b5 = 0;   // posiciones del 0x182 (herramientas/can/multipiloto.md)
int mando = 0;

// ================= pedal de hombre muerto EMULADO (04-dic; herramientas/emulador_pedal/PEDAL_DOBLE.md) =================
// GPIO27 -> IN de los dos módulos de relé (alto = PISADO). GPIO35 lee el VCC de los módulos después del interruptor
// (paro) por un divisor 10k/20k: ~3100 mV con 5 V, ~0 cortado. Banco del 04-dic: las 9 pruebas de PEDAL_BANCO.md bien.
// Reglas (docs/19 y el manual: nunca encender pisando, 9.18.2):
//   · arranca DISPARADO; 'R' rearma (solo con paro OK, latido vivo y el pedido de pie suelto) -> SUELTO
//   · pisa solo si: pedido e=1 visto DESDE suelto, marcha m=0 en ese instante, CAN OPERACIONAL y paro OK
//   · DISPARA (suelta y pide 'R'): watchdog 200 ms, paro cortado, CAN deja de estar OPERACIONAL, 'X'
//   · soltar el pedido (e=0) suelta, sin disparar
const int PIN_PIE = 27, PIN_PARO = 35;
enum Pie { PIE_DISPARADO, PIE_SUELTO, PIE_PISADO };
Pie pie = PIE_DISPARADO;
bool paroOk = false, vioPieSuelto = false, avisoPie = false;
int mvParo = 0, pedidoPie = 0;
uint32_t tParoCambio = 0;
const char* nombrePie(int p) { return p == PIE_PISADO ? "PISADO" : p == PIE_SUELTO ? "SUELTO" : "DISPARADO"; }
void dispararPie(const char* porque) {
  digitalWrite(PIN_PIE, LOW);
  if (pie != PIE_DISPARADO) Serial.printf("EV PIE DISPARADO: %s -> pedal SUELTO ('R' para rearmar)\n", porque);
  pie = PIE_DISPARADO; vioPieSuelto = false;
}

// ================= volcado de tramas que cambian (09-dic: buscar los botones de la pantalla con el pedal pisado) =====
// 'D1' / 'D0'. Por cada id: imprime «C <ms> <id> <datos>» cuando los datos cambian, como mucho 1 vez cada 100 ms por id
// (a 115200 no entra el bus entero, ~1000 tramas/s). Lo usa herramientas/rig/grabar_teleop.py.
bool volcar = false;
const int MAX_IDS = 96;
uint32_t vId[MAX_IDS], vT[MAX_IDS]; uint8_t vDat[MAX_IDS][8], vLen[MAX_IDS]; bool vPend[MAX_IDS];
int nIds = 0;
void volcarTrama(const twai_message_t& m) {
  int k = 0;
  while (k < nIds && vId[k] != m.identifier) k++;
  if (k == nIds) { if (nIds >= MAX_IDS) return; vId[k] = m.identifier; vT[k] = 0; vLen[k] = 0xFF; vPend[k] = false; nIds++; }
  bool cambio = m.data_length_code != vLen[k] || memcmp(vDat[k], m.data, m.data_length_code) != 0;
  if (cambio) { memcpy(vDat[k], m.data, 8); vLen[k] = m.data_length_code; vPend[k] = true; }
  uint32_t ahora = millis();
  if (vPend[k] && ahora - vT[k] >= 100) {
    char h[17] = {0};
    for (int i = 0; i < vLen[k] && i < 8; i++) sprintf(h + 2 * i, "%02X", vDat[k][i]);
    Serial.printf("C %lu %03lX %s\n", (unsigned long)ahora, (unsigned long)vId[k], h);
    vT[k] = ahora; vPend[k] = false;
  }
}

int parking = -1, tortuga = -1;   // 09-dic: -1 = todavía no se vio el SDO de la pantalla
// ================= timón (timon_lazo) =================
const float Vo = 2.47, Va = 1.98;
const float kV = 1.380, oV = 0.093, kC = 1.374, oC = 0.123;  // placa soldada, banco 27-nov (protoboard: 1.381/0.131, 1.386/0.115)
const int DAC_V = 25, DAC_C = 26;
const uint32_t ID_ANG = 0x184;
// ---- odometría (23-nov): 0x188 b2-b3 int16 x 7.30e-4 = m/s de la rueda motriz (+ = hacia las uñas) ----
const uint32_t ID_VEL = 0x188;
const float ESCALA_VEL = 6.48e-4f;   // MT 122, 10-dic: 6.61e-4 x 0.98 (tiza: recta 01-dic 0.98-0.99, G3 avance 0.981, giro G3/G8/G9 0.977/0.987/0.975). Antes 6.61e-4 (3 m de cinta a ojo, 01-dic); el 118 era 7.30e-4
float vel = 0, dist = 0, recorrido = 0;  // m/s, m con signo, m sin signo
uint32_t tVel = 0;
const float ANG_MIN = -120.0f, ANG_MAX = 100.0f,  /* 07-dic: era -100/78, recortaba antes del tope (C3 dio -99.6 / 77.7); el tope lo pone el equipo y SIN_RESP suelta */ BANDA = 0.5f, KP = 30.0f, RATE_MAX = 180.0f, RATE_MIN = 25.0f;
const uint32_t SIN184_MS = 300, SIGNO_MS = 600, STALL_MS = 2000, ARRANQUE_MS = 400;   // 01-dic: SIGNO 400->600, STALL 1500->2000
const float AVANCE_MIN = 0.3f, SIGNO_GRADOS = 2.0f;                                  // 01-dic: 1° -> 2° (la inercia pasaba 1.8°)
uint32_t tMov = 0; float angMov = 0;                                                 // último avance de la rueda
float theta = 0, gps = 0, obj = 0, ang = NAN, angEmpuje = 0;
int signo = +1;                        // placa soldada (01-dic): +1. Protoboard 23-nov era -1 (verde/café cruzados entre las dos)
bool hayObj = false;
int dirEmpuje = 0;
uint32_t tAng = 0, n184 = 0, hz184 = 0, tHz = 0, tEmpuje = 0;
const char* estTim = "QUIETO";

uint32_t tLinea = 0;
bool latidoVivo = false;
unsigned long tPrev;
String buf;

// ---------------- CAN ----------------
twai_timing_config_t tcfg = TWAI_TIMING_CONFIG_250KBITS();
twai_filter_config_t fcfg = TWAI_FILTER_CONFIG_ACCEPT_ALL();
void instalar(twai_mode_t modo) {
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT(PIN_TX, PIN_RX, modo);
  g.rx_queue_len = 64; g.tx_queue_len = (modo == TWAI_MODE_NORMAL) ? 8 : 0;
  twai_driver_install(&g, &tcfg, &fcfg); twai_start();
}
void mandar(uint32_t id, const uint8_t* d, uint8_t n) {
  twai_message_t m = {}; m.identifier = id; m.data_length_code = n; if (n) memcpy(m.data, d, n);
  if (twai_transmit(&m, pdMS_TO_TICKS(5)) == ESP_OK) enviadas++;
}
void aCero() { b0 = b1 = b2 = b4 = b5 = 0; mando = 0; }
void armar182(uint8_t* d) {
  d[0] = b0; d[1] = b1; d[2] = b2;
  d[3] = (b5 & 0x03) ? 255 : 0;        // east / west apretados
  d[4] = b4; d[5] = b5; d[6] = 0;
  d[7] = (b5 & 0x0C) ? 255 : 0;        // north / south apretados
}
void bootup() {
  const uint8_t b = 0x00; mandar(0x700 + NODO, &b, 1);
  estado = PREOP; thb = millis();
  Serial.printf("EV nodo 2: boot-up 702 00\n");
}
void atender(const twai_message_t& m) {
  uint32_t id = m.identifier;
  if (id == 0x000 && m.data_length_code >= 2 && (m.data[1] == NODO || m.data[1] == 0) && estado != SIN_BOOT) {
    switch (m.data[0]) {
      case 0x01: estado = OPERACIONAL; aCero(); Serial.println("EV nodo 2: NMT START -> operacional (182 en cero)"); break;
      case 0x02: estado = PARADO; Serial.println("EV nodo 2: NMT STOP"); break;
      case 0x80: estado = PREOP; Serial.println("EV nodo 2: NMT PRE-OP"); break;
      case 0x81: case 0x82: Serial.println("EV nodo 2: NMT RESET"); bootup(); break;
    }
  } else if (id == 0x600 + NODO && estado != SIN_BOOT) {
    if (m.data[0] == 0x40 && m.data[1] == 0x00 && m.data[2] == 0x10 && m.data[3] == 0x00) {
      const uint8_t r[8] = {0x43, 0x00, 0x10, 0x00, 0, 0, 0, 0}; mandar(0x580 + NODO, r, 8);
    } else if ((m.data[0] & 0xE0) == 0x40) {
      const uint8_t ab[8] = {0x80, m.data[1], m.data[2], m.data[3], 0x00, 0x00, 0x02, 0x06}; mandar(0x580 + NODO, ab, 8);
    }
  } else if (id == 0x080 && estado == OPERACIONAL) {
    uint8_t d[8]; armar182(d);           // PDO síncrono: sale detrás del SYNC
    mandar(0x180 + NODO, d, 8);
  } else if (estado == SIN_BOOT && tGrupo == 0 && m.data_length_code == 1 && m.data[0] == 0x00 &&
             (id == 0x701 || id == 0x704 || id == 0x707 || id == 0x708 || id == 0x71E)) {
    tGrupo = millis();
    Serial.printf("EV nodo 2: grupo detectado (%03lX), boot-up en %lu ms\n", (unsigned long)id, (unsigned long)RETARDO_BOOT);
  }
}
void silencio() {
  twai_stop(); twai_driver_uninstall(); instalar(TWAI_MODE_LISTEN_ONLY);
  armado = false; estado = SIN_BOOT; tGrupo = tPrimeraTrama = 0; aCero();
  Serial.println("EV SILENCIO: LISTEN_ONLY, no transmitimos nada ('A' para rearmar)");
}

// ---------------- timón ----------------
int code(float vdac) { if (vdac < 0) vdac = 0; if (vdac > 3.3) vdac = 3.3; return (int)(vdac / 3.3 * 255.0 + 0.5); }
void sacar(float verde, float cafe) { dacWrite(DAC_V, code((verde - oV) / kV)); dacWrite(DAC_C, code((cafe - oC) / kC)); }
void pararTimon(const char* porque, const char* e) {
  hayObj = false; gps = 0; dirEmpuje = 0; estTim = e;
  if (porque) Serial.printf("EV timon: %s -> volante quieto\n", porque);
}

// ---------------- serie ----------------
void linea(String s) {
  s.trim();
  if (!s.length()) return;
  char c = s[0];
  if (s == "A") {
    if (!armado) { twai_stop(); twai_driver_uninstall(); instalar(TWAI_MODE_NORMAL); armado = true;
                   Serial.println("EV ARMADO (modo normal, esperando el bus)"); }
    return;
  }
  if (s == "X") { silencio(); pararTimon(NULL, "QUIETO"); dispararPie("X (silencio)"); return; }
  if (s == "R") {
    if (pie != PIE_DISPARADO) Serial.printf("EV PIE: ya estaba rearmado (%s)\n", nombrePie(pie));
    else if (!paroOk) Serial.printf("EV PIE: no rearma, paro CORTADO (GPIO35 = %d mV)\n", mvParo);
    else if (!latidoVivo) Serial.println("EV PIE: no rearma, sin latido (la ventana no manda L)");
    else if (pedidoPie) Serial.println("EV PIE: no rearma, el pedido de pie esta apretado (soltalo)");
    else { pie = PIE_SUELTO; vioPieSuelto = false; avisoPie = false;
           Serial.printf("EV PIE REARMADO: SUELTO (GPIO35 = %d mV). Pisa con e=1 desde suelto y marcha en 0\n", mvParo); }
    return;
  }
  if (s == "Z") { dist = 0; recorrido = 0; Serial.println("EV odometria en cero"); return; }
  if (s == "D1" || s == "D0") { volcar = (s == "D1"); nIds = 0;
    Serial.printf("EV VOLCADO %s (C <ms> <id> <datos> cada trama que cambia, max 1 cada 100 ms por id)\n", volcar ? "ON" : "OFF");
    return; }
  if (s == "S") { signo = -signo; pararTimon(NULL, "QUIETO"); Serial.printf("EV timon: sentido %+d\n", signo); return; }
  if (c != 'L') return;
  tLinea = millis(); latidoVivo = true;
  const char* p = s.c_str();
  auto campo = [&](const char* k, int def) { const char* q = strstr(p, k); return q ? atoi(q + strlen(k)) : def; };
  int vm = constrain(campo(" m=", 0), -255, 255), vy = constrain(campo(" y=", 0), -255, 255);
  int vp = constrain(campo(" p=", 0), -255, 255), vb = campo(" b=", 0) & 0x0F, vh = campo(" h=", 0) ? 1 : 0;
  mando = vm;
  pedidoPie = campo(" e=", 0) ? 1 : 0;      // 04-dic: pedido del pedal (sin el campo = 0 = suelto)
  b1 = (uint8_t)abs(vm); b0 = (uint8_t)abs(vy); b2 = (uint8_t)abs(vp); b5 = (uint8_t)vb;
  b4 = (vm > 0 ? 0x02 : vm < 0 ? 0x04 : 0) | (vy > 0 ? 0x08 : vy < 0 ? 0x10 : 0) |
       (vp > 0 ? 0x40 : vp < 0 ? 0x20 : 0) | (vh ? 0x01 : 0);
  const char* pr = strstr(p, "r=");
  if (pr) {
    // 23-nov: «r=-» es sin objetivo, pero «r=-20.0» es un objetivo negativo (antes se tomaba como «-»)
    if (pr[2] == '-' && !isdigit((unsigned char)pr[3])) { if (hayObj) pararTimon(NULL, "QUIETO"); }
    else if (!isnan(ang)) {
      float o = constrain(atof(pr + 2), ANG_MIN, ANG_MAX);
      if (!hayObj) { dirEmpuje = 0; estTim = "YENDO"; }
      obj = o; hayObj = true;
    }
  }
}

void setup() {
  pinMode(PIN_PIE, OUTPUT); digitalWrite(PIN_PIE, LOW);   // lo PRIMERO: el pedal suelto (nunca encender pisando)
  pinMode(PIN_PARO, INPUT);
  Serial.begin(115200);
  sacar(Vo + Va, Vo);
  instalar(TWAI_MODE_LISTEN_ONLY);
  tPrev = micros();
  Serial.println("EV teleop_wasd listo: CAN solo escucha hasta 'A'; timon con lazo, sentido -1");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (buf.length()) { linea(buf); buf = ""; } }
    else if (buf.length() < 40) buf += c;
  }

  twai_message_t m;
  while (twai_receive(&m, 0) == ESP_OK) {
    // 09-dic: la pantalla le escribe al nodo 3 (SDO 0x603, objeto 0x5651.01, 4 bytes) el estado de sus botones:
    // byte 4 bit 7 = PARKING, byte 5 bit 7 = TORTUGA (grabar_pantalla_20261209-121957, 10 de 10 pasos). Solo se lee.
    if (m.identifier == 0x603 && m.data_length_code >= 6 && m.data[0] == 0x23 && m.data[1] == 0x51 &&
        m.data[2] == 0x56 && m.data[3] == 0x01) {
      int p = (m.data[4] & 0x80) ? 1 : 0, t = (m.data[5] & 0x80) ? 1 : 0;
      if (p != parking || t != tortuga) Serial.printf("EV PANTALLA: parking %s, tortuga %s\n", p ? "SI" : "NO", t ? "SI" : "NO");
      parking = p; tortuga = t;
    }
    if (m.identifier == ID_ANG && m.data_length_code >= 4) {
      ang = (int16_t)(m.data[2] | (m.data[3] << 8)) / 100.0f; tAng = millis(); n184++;
    }
    if (m.identifier == ID_VEL && m.data_length_code >= 4) {   // integrar como descifrar: valor anterior x dt
      uint32_t t = millis();
      if (tVel) { float dt = (t - tVel) / 1000.0f; if (dt > 0.1f) dt = 0.1f; dist += vel * dt; recorrido += fabsf(vel) * dt; }
      vel = (int16_t)(m.data[2] | (m.data[3] << 8)) * ESCALA_VEL; tVel = t;
    }
    if (armado && tPrimeraTrama == 0) tPrimeraTrama = millis();
    if (armado) atender(m);
    if (volcar) volcarTrama(m);
  }
  uint32_t ahora = millis();
  if (ahora - tHz >= 1000) { hz184 = n184; n184 = 0; tHz = ahora; }

  // watchdog: sin línea L -> 182 a cero y volante quieto
  if (latidoVivo && (int32_t)(ahora - tLinea) > (int32_t)WATCHDOG_MS) {
    latidoVivo = false; aCero(); pararTimon(NULL, "QUIETO");
    Serial.println("EV WATCHDOG: sin latido -> 182 a CERO, volante quieto");
    dispararPie("WATCHDOG (200 ms sin latido)");
  }

  // pedal: el paro (GPIO35, histéresis 2000/1200 mV, 20 ms estable) y las reglas de arriba
  mvParo = analogReadMilliVolts(PIN_PARO);
  bool paroAhora = mvParo > 2000 ? true : (mvParo < 1200 ? false : paroOk);
  if (paroAhora != paroOk) {
    if (!tParoCambio) tParoCambio = ahora;
    if (ahora - tParoCambio >= 20) {
      paroOk = paroAhora; tParoCambio = 0;
      if (!paroOk) { Serial.printf("EV PARO: CORTE (GPIO35 = %d mV)\n", mvParo); dispararPie("paro cortado"); }
      else Serial.printf("EV PARO: 5 V de vuelta (GPIO35 = %d mV). El pedal sigue DISPARADO: 'R'\n", mvParo);
    }
  } else tParoCambio = 0;
  if (pie != PIE_DISPARADO && armado && estado != OPERACIONAL && estado != SIN_BOOT) dispararPie("CAN no operacional");
  // el estado OPERACIONAL no se cae solo con la llave apagada (01-dic): el bus vivo se ve en el 0x184 (50 Hz)
  bool busVivo = !isnan(ang) && (int32_t)(ahora - tAng) < 300;
  if (pie == PIE_PISADO && !busVivo) dispararPie("sin 0x184 (¿llave apagada?)");
  if (pie != PIE_DISPARADO) {
    if (!pedidoPie) {
      vioPieSuelto = true; avisoPie = false;
      if (pie == PIE_PISADO) { pie = PIE_SUELTO; Serial.println("EV PIE: SUELTO (pedido soltado)"); }
    } else if (pie == PIE_SUELTO && vioPieSuelto) {
      const char* no = NULL;
      if (mando != 0) no = "con la marcha puesta (arranque en cero: solta todo y volve a pisar)";
      else if (!(armado && estado == OPERACIONAL && busVivo)) no = "con el CAN no operacional (nunca encender pisando)";
      else if (!paroOk) no = "con el paro cortado";
      if (no) { if (!avisoPie) Serial.printf("EV PIE: no pisa %s\n", no); avisoPie = true; vioPieSuelto = false; }
      else { pie = PIE_PISADO; Serial.printf("EV PIE: PISADO (GPIO35 = %d mV)\n", mvParo); }
    }
  }
  digitalWrite(PIN_PIE, pie == PIE_PISADO ? HIGH : LOW);

  // nodo 2
  if (armado) {
    if (estado == SIN_BOOT && tGrupo && ahora - tGrupo >= RETARDO_BOOT) bootup();
    if (estado == SIN_BOOT && !tGrupo && tPrimeraTrama && ahora - tPrimeraTrama >= PLAN_B_MS) {
      Serial.println("EV nodo 2: plan B, bus vivo 15 s sin grupo"); bootup();
    }
    if (estado != SIN_BOOT && ahora - thb >= PERIODO_HB_MS) {
      thb = ahora; uint8_t s = (estado == OPERACIONAL) ? 0x05 : (estado == PARADO ? 0x04 : 0x7F);
      mandar(0x700 + NODO, &s, 1);
    }
  }

  // timón: lazo cerrado
  float pedido = 0;
  if (hayObj && (isnan(ang) || (int32_t)(ahora - tAng) > (int32_t)SIN184_MS)) pararTimon("SIN 0x184", "SIN_184");
  if (hayObj) {
    float err = obj - ang;
    if (fabsf(err) < BANDA) { estTim = "LLEGO"; dirEmpuje = 0; }
    else {
      pedido = constrain(KP * err, -RATE_MAX, RATE_MAX);
      if (fabsf(pedido) < RATE_MIN) pedido = pedido > 0 ? RATE_MIN : -RATE_MIN;
      estTim = "YENDO";
      int dir = pedido > 0 ? 1 : -1;
      if (dir != dirEmpuje) { dirEmpuje = dir; tEmpuje = ahora; angEmpuje = ang; tMov = ahora; angMov = ang; }
      // 01-dic: la rueda TARDA EN ARRANCAR (se oye el motor). Si el volante sigue girando mientras tanto, node 4 hace
      // después todo lo acumulado de golpe (13:22:04: de 0.7° a 39.8° con el volante ya yendo al revés).
      // Anti-acumulación: se empuja hasta ARRANQUE_MS sin avance; después el volante se queda QUIETO (ESPERA) hasta
      // que la rueda avance AVANCE_MIN. El avance se cuenta desde el punto más atrasado (la rueda puede seguir un poco
      // para el lado anterior por la inercia antes de arrancar para este).
      if ((ang - angMov) * dir < 0) angMov = ang;
      else if ((ang - angMov) * dir >= AVANCE_MIN) { tMov = ahora; angMov = ang; }
      float avance = (ang - angEmpuje) * dirEmpuje;
      if (ahora - tEmpuje > SIGNO_MS && avance < -SIGNO_GRADOS) { pararTimon("SENTIDO AL REVES (S invierte)", "SIGNO_MAL"); pedido = 0; }
      else if (ahora - tMov > STALL_MS) { pararTimon("SIN RESPUESTA", "SIN_RESP"); pedido = 0; }
      else if (ahora - tMov > ARRANQUE_MS) { pedido = 0; estTim = "ESPERA"; }
    }
  }
  gps = pedido * signo;
  unsigned long tu = micros(); float dt = (tu - tPrev) / 1e6; tPrev = tu;
  theta += gps * (PI / 180.0f) * dt;
  if (theta > 6.28318f) theta -= 6.28318f;
  if (theta < 0) theta += 6.28318f;
  sacar(Vo + Va * cos(theta), Vo + Va * sin(theta));

  static uint32_t tp = 0;
  if (ahora - tp >= 100) {
    tp = ahora;
    twai_status_info_t st; twai_get_status_info(&st);
    char o[12]; if (hayObj) snprintf(o, sizeof o, "%.1f", obj); else strcpy(o, "-");
    const char* ne[] = {"SIN_BOOT", "PREOP", "OPERACIONAL", "PARADO"};
    uint8_t d[8]; armar182(d);
    Serial.printf("T can=%s arm=%d m=%d x182=%02X%02X%02X%02X%02X%02X%02X%02X ang=%.2f obj=%s gps=%.0f tim=%s vel=%.3f dist=%.3f camino=%.3f hz184=%lu tec=%lu rec=%lu bus=%s pie=%s paro=%d tortuga=%s parking=%s\n",
                  ne[estado], armado ? 1 : 0, mando, d[0], d[1], d[2], d[3], d[4], d[5], d[6], d[7],
                  isnan(ang) ? 0.0f : ang, o, gps, estTim, vel, dist, recorrido, (unsigned long)hz184,
                  (unsigned long)st.tx_error_counter, (unsigned long)st.rx_error_counter,
                  st.state == TWAI_STATE_RUNNING ? "ok" : (st.state == TWAI_STATE_BUS_OFF ? "OFF" : "?"),
                  nombrePie(pie), mvParo, tortuga < 0 ? "?" : (tortuga ? "SI" : "NO"), parking < 0 ? "?" : (parking ? "SI" : "NO"));
  }
  delayMicroseconds(500);
}
