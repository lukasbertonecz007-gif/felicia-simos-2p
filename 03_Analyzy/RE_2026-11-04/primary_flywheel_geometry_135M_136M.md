# Primary-source flywheel reference for Felicia 1.3 MPI (135M/136M)

Date: 2026-11-04. Bounded read-only research. No ECU, vehicle, sensor, or programmer was accessed. No BIN or existing analysis report was changed.

## Finding

A Škoda workshop manual supplies a Felicia 1.3-specific flywheel segment reference for engine codes 135M/136M. In the manual's 01.98 edition (publication 500.5202.07.15), printed page 13-17 says to set cylinder 1 at TDC, align the crank pulley mark with `0` on the block, and put cylinder 4 valves in overlap. On printed page 13-18, the 135M/136M flywheel's interrupted segment—formed by the machined edges of grooves `A` and a tooth `B`—must face the engine oil sump. The same page gives a different orientation for older 135/135B/136B engines: their grooved interruption faces the cylinder head.

This is positive primary evidence that the MPI flywheel has a distinct, asymmetric reference feature and a prescribed physical orientation at the engine's TDC/valve-timing setup. It is relevant to the six-transition pattern found in the firmware. The drawing makes such a pattern plausible, but it does not label a count of sensed edges or windows; no physical transition count or 180-degree interval is claimed here.

## Source identity and rendered-page inspection

- Factory document: *Dílenská příručka FELICIA — Motor 1,3 l, mechanická část*, ŠKODA AUTO a.s. The compiled manual's technical-data table on printed page 00-2 lists 135M and 136M as 1.3-litre engines with `Simos 2P` mixture preparation (edition 01.97, publication 500.5202.05.15). This establishes the engine-code scope of the mechanical-manual table.
- The relevant current flywheel instructions are printed pages 13-17 and 13-18, both marked edition 01.98, publication 500.5202.07.15. Page 13-17 identifies the TDC and valve-overlap setup for 135M/136M; page 13-18 labels the MPI figure `S13-0067`.
- The original is hosted at a mirror: [ŠKODA Felicia 1.3 l workshop manual](http://milos.wrp.cz/rock/felicia/1_3l.pdf). The downloaded local copy is [Skoda_Felicia_1_3L_Workshop_Manual_500.5202.pdf](../../02_Stazene_podklady/Skoda_Felicia_1_3L_Workshop_Manual_500.5202.pdf).
- Local file: 14,068,313 bytes; SHA-256 `025062ff2d748d3cbe048663629e5fb32cad70f20ca7e25dea766b0f6446d781`; 138 PDF pages. The HTTPS endpoint failed certificate-name validation, so the public static PDF was downloaded over HTTP. The saved file opens as a PDF and its edition, publication numbers, text, and page figures match the indexed manual.
- Rendered with Poppler at 200 dpi and visually inspected: PDF page 23 is printed page 13-17; PDF page 24 is printed page 13-18. Persistent copies: [13-17](factory_geometry_pages/engine_13-17.png), [13-18](factory_geometry_pages/engine_13-18.png), and the Simos [28-3 sensor view](factory_geometry_pages/simos_28-3.png).

## What the figure does and does not show

The 13-18 figure shows the starter ring gear and a cutout/segment interruption with the `A`-marked machined features and a separate `B`-marked tooth. Its A callout has multiple leaders, but the drawing does not dimension the features or state how many signal transitions the sensor sees. The illustration includes flywheel mounting holes but gives no locating-pin datum or angular relation from a hole to a sensed edge. Neither 13-17 nor 13-18 depicts the G28 sensor or its mounting position.

The TDC and valve-overlap procedure plus the oil-sump orientation establishes a qualitative assembly relation. It does not state a crank-angle value between TDC and a rising or falling sensor edge. The drawing must not be used to estimate degrees from pixel geometry.

## Other primary-source limits checked

The Felicia Simos 2P workshop manual, publication 500.5216.03.15 (edition 05.99), labels the engine-speed sensor G28, shows its three-pin connector, specifies at least 5 V between the outer pins during its check, and maps connector pins 1/2/3 to ECU sockets 62/76/67 (printed pages 28-3/28-5). This is consistent with an actively powered sensor, but those pages do not relate a G28 edge to the flywheel feature or give a tooth/window count. [ŠKODA Felicia Simos 2P workshop manual](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf).

On printed page 28-1 the same manual says to disconnect the Hall-sender connector when cranking without starting, for example during a compression-pressure check. This confirms the Hall signal is relevant to starting/engine operation, but does not state the compression stroke's sensed edge or its angle. The 1.3 mechanical manual's printed page 00-2 gives compression ratios and valve timing in degrees; these are not ignition timing. The Simos manual's knock-control measuring groups use crankshaft degrees for knock retard, not an absolute ignition reference. No 135M/136M base-timing procedure or fixed spark angle tied to G28 was located in the checked factory material.

The 11.96 Škoda electrical-schematics sheet 31/4 labels an engine-speed Hall sender G40 and a three-pin connector, while the 05.99 Simos manual uses G28 for the engine-speed sensor. The labels differ across these primary documents; this note does not equate G28 and G40 or infer that the schematic resolves the trigger pattern. [ŠKODA Felicia electrical schematics](https://milos.wrp.cz/rock/felicia/schemata.pdf).

No factory source located in this bounded pass states the physical edge count, edge spacing, missing-feature angle, sensor-to-feature phase, exact G28 edge polarity used for timing, or the angular interval represented by firmware variable `D`. The existing `E002 ≈ 7,500,000 / D` and phase-fraction arithmetic therefore still needs a separate proven link from captured intervals to crank degrees before converting calibration bytes to degrees BTDC.

## Search boundary

Inspected the local Simos 2P extract and the factory Felicia 1.3 manual pages around 13-17/13-18; checked the Felicia Simos 2P sensor test pages and the Felicia 11.96 wiring-diagram sheet 31/4. A targeted search for 135M/136M G28 flywheel timing/geometry found no more precise factory dimensions or synchronization-angle statement. AHT 1.0 and other VW Simos geometry are not transferred to this application.
