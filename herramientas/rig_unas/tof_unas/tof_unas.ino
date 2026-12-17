// tof_unas.ino · la extensión del pantógrafo con una VL53L1X (17-dic-2026)
// Biblioteca: «VL53L1X» de Pololu (Gestor de bibliotecas). ESP32: SDA 21, SCL 22, VIN 3.3 V, GND.
// Sale por USB a 115200, una línea por medida:  TOF,<ms del ESP>,<mm>,<estado>   (estado 0 = válida)
// Solo mide. No se conecta a nada del equipo.
#include <Wire.h>
#include <VL53L1X.h>

VL53L1X tof;

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  Wire.setClock(400000);
  tof.setTimeout(100);
  if (!tof.init()) {
    while (true) { Serial.println("TOF,ERROR,no responde la VL53L1X"); delay(1000); }
  }
  tof.setDistanceMode(VL53L1X::Long);   // hasta ~4 m bajo techo
  tof.setROISize(4, 4);                 // cono de ~15° (de 27°): que vea la banderita, no las tijeras
  tof.setMeasurementTimingBudget(33000);
  tof.startContinuous(40);              // 25 Hz
}

void loop() {
  uint16_t mm = tof.read();
  Serial.print("TOF,"); Serial.print(millis()); Serial.print(',');
  Serial.print(mm); Serial.print(','); Serial.println((int)tof.ranging_data.range_status);
}
