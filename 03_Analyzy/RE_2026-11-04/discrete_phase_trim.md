# Diskrétní korekční tabulka 0x113BA

Doloženo přímo z raw bajtů ve vlastním 5WP4326, OK4326 a AC4329:

- Osa na 0x1086C: u8 count 8, raw uzly [0, 3, 6, 16, 27, 94, 125, 250].
- Podmíněný RPM/32 display uzlů: [0, 96, 192, 512, 864, 3008, 4000, 8000]; jde o podmíněné zobrazení, ne jednotku vystupní tabulky.
- Tabulka na 0x113BA je 8×u8 a všech osm hodnot je 0x80.
- C4BA prohledává osu zpětně a vrací clamped lower-bin index; C532 načte příslušný bajt bez interpolace.

Pro každý z 256 možných vstupů E24E vrátí lookup hodnotu 0x80. Následující ADDB #0x80 vytvoří bajt 0, MOVBS jej sign-extenduje jako 0. BF26 proto pro všech 256 možných base bajtů vrací původní hodnotu. Prošlo 65 536 kombinací E24E × base-byte bez neshody.

Neutrální kódování 0x80 → signed offset 0 je zde ověřené. **Fyzikální význam, stupně klikové hřídele, timerový čas i jednotka výstupu zůstávají UNPROVEN.**

Raw bajty, hashe všech tří obrázků, helper slice checks, Ghidra raw-decode cross-checks a testovací detaily jsou v discrete_phase_trim.json. Skript verify_discrete_phase_trim_2026_11_04.py report reprodukuje. Vstupní BINy nebyly změněny.
