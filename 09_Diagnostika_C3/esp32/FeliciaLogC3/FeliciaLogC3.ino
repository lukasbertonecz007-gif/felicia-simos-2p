// Felicia 1.3 MPI, 5WP4326. USB CDC on boot. No action on the vehicle at boot.
#include "FeliciaRead.h"

void setup() { fel::initBridge(); }
void loop() { fel::poll(); }
