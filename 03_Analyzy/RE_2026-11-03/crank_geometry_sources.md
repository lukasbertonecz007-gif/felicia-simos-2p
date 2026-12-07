# Crank trigger geometry sources — Felicia 1.3 MPI / Simos 2P

Date: 2026-11-03  
Scope: bounded primary-source search for the crankshaft trigger pattern and the angle from G28 trigger edge(s) to TDC on Škoda Felicia 1.3 MPI, engine families 781.135/781.136. No hardware was accessed.

## Finding

I did not find a primary source that establishes the exact segment/tooth pattern, angular spacing, TDC edge, or angular offset for the Felicia 1.3 MPI 781.135/781.136. The checked Škoda workshop material and FIA homologation confirm the Simos 2P/G28 application, but do not specify that geometry.

Do not apply the VW 1.0 AHT geometry below to the Felicia 1.3 tables. Sharing the Simos 2P name is not evidence that both engines use the same trigger geometry.

## Felicia 1.3 MPI sources checked

### Škoda workshop manual: Simos 2P

The scanned workshop manual is titled *Felicia — Vstřikovací a zapalovací zařízení Simos 2P*. Its title/edition pages identify Škoda Auto and publication 500.5216.00.15 (10/1996); supplements include 500.5216.04.15 (11/1999). The available copy is hosted at a mirror, not on Škoda’s current site: [Škoda Felicia Simos 2P workshop manual (PDF mirror)](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf).

Relevant printed pages:

- **28-3:** identifies the engine speed sensor G28, a three-pin connector, and its installation location. It does not describe the flywheel trigger segments or angular positions.
- **28-5:** gives an electrical diagnostic procedure: check for at least 5 V between the outer connector pins, check continuity/shorts between connector pins and ECU sockets 62/76/67, then replace G28 if wiring is sound. It provides no wheel pattern, tooth count, trigger edge, or TDC angle.

The local extracted copy at `02_Stazene_podklady/MPI_Simos_2P_extracted.txt` agrees with those page contents. The diagnostic entry for fault 00513 mentions sensor spacing being too large or too small, but gives no numeric air gap or crank-angle relationship.

### FIA homologation extension for Felicia MPI 1.3

The FIA Historic Database contains [homologation form A-5528, extension 13/02 ET](https://historicdb.fia.com/sites/default/files/car_attachment/1600890002/homologation_form_number_5528_group_n.pdf). The extension identifies “Felicia MPI 1.3”, valid from 1 March 1997. Article 324 names Siemens Simos 2P and lists a crankshaft-position sensor; section XIV lists sensor 7 as the crankshaft-position sensor.

This is useful confirmation of the 1.3 MPI/Simos 2P/G28 application. The extension does not give 781.135/781.136 engine codes in the searchable text and does not show or dimension the flywheel trigger pattern or TDC edge. The drawing is a component-location illustration, not a trigger-wheel drawing.

## Related VW source — not transferable to 1.3 MPI

[VW Self-Study Programme 203](https://www.volkspage.net/technik/ssp/ssp/SSP_203.pdf) is for the **1.0-litre, 37 kW AHT** engine (engine code and application are identified on printed page 4 / PDF page 3). Printed page 14 / PDF page 13 describes that engine’s G28/TDC recognition: a continuous segment gap and a segment gap with an additional tooth; the edges produce pulses 48° crank angle apart for each firing cylinder; at cylinder-1 TDC the toothed gap faces the sump; and the crankcase TDC mark is 24.5° after the continuous-gap edge.

Those are AHT-specific statements in a 1.0-litre engine self-study programme. They do **not** establish the trigger geometry for the Felicia’s 1.3 MPI 781.135/136. The linked copy is hosted by Volkspage; the document itself is VW SSP 203.

## Conclusion for map/phase work

For the Felicia 1.3 MPI dump, the G28 angular reference, missing-segment/extra-tooth pattern, pulse spacing, and edge-to-TDC offset remain **unverified** from the primary documents found in this bounded search. Keep any phase assignment that depends on those angles provisional. A 1.3-specific Škoda drawing or workshop procedure that dimensionally relates the flywheel features to TDC is still needed.

## Search boundary

Checked the local Škoda Simos 2P workshop manual and its G28 pages, FIA A-5528 extension 13/02 ET for Felicia MPI 1.3, and the cited VW SSP 203 to identify and scope the related 1.0 AHT geometry. Searched for 781.135/781.136 and crankshaft-position/flywheel/trigger-tooth geometry in the FIA document. This result means “not located in the checked sources”, not proof that no such factory drawing exists elsewhere.
