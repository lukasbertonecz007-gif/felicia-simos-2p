# Hranice čtení tří nepřiřazených úseků kalibrace

5. 12. 2026. **Úseky `10D2D–10D30`, `10D79–10D86` a `11DC8–11DDF` zůstávají nepřiřazené.** Sousední lookupy mají doložené meze a žádný z nich těchto 42 bajtů nečte. V prohledaných instrukčních formách se další funkční čtenář v motorové části neprokázal. Inventář zůstává na **171/184**. [Konsolidovaný inventář](../RE_2026-12-03/prehled_inventury.md) · [Raw výsledky ve čtyřech obrazech](neprirazene_cteci_meze_raw.json) · [Ověřovací skript](../../04_Skripty/verify_unassigned_calibration_readers_2026_12_05.py)

## Meze sousedních lookupů

Cílený model přehrál instrukce pro výběr indexu a čtení buněk pro všech **256 hodnot** osmibitového vstupu u osmi okolních volání ve vlastním 5WP4326, OK4326, AC4329 a 5WP4352. To je **8192 průchodů** a dalších **1024 kontrol** pomocného selektoru druhé osy. Evidence obsahuje přístupy na obou krajích vstupu, čitelné rozsahy buněk a hashe pomocníků. Kód kontrolovaných volání i pomocníků je přímo ve vlastním obrazu a shoduje se s referencemi. Použité datové adresy vycházejí z běžného `DPP0=4` na `17A9E`. [Adresování DPP a jeho meze](../RE_2026-11-04/dpp_context_audit.md)

| Úsek, hranice včetně | Co kód skutečně čte |
|---|---|
| **`10D2D–10D30`** | `15982` připraví ze čtyřbodové osy `10657` index 0–3. `1598A→C532` přečte jeden byte `10D29+index`, nejvýš **`10D2C`**. Předchozí `169D4` končí na `10D28`. Otáčkový čítač přes `09734→C3A8` čte až od `10D31`. |
| **`10D79–10D86`** | `15668→C264` připraví čtyři body z osy `1067E`. Volání `15670` s bází `10D75` a `1567C` s bází `10D71` sdílejí index. `C3A8` uvnitř osy může přičíst 1 pro druhou buňku, na horním kraji ji už nečte. Poslední čtené bajty jsou **`10D78`** a **`10D74`**. Následující matice `10D87` předává vlastní bázi a používá nezáporné indexy obou os. |
| **`11DC8–11DDF`** | `0A744→C4BA` připraví index `F66F=0–15` z osy `106EB`. `0A750→C4E0` zapisuje druhý index a délku do `F66E/F670`. Volání na `A758` používá jednorozměrný wordový čtenář `C53E`, který bere pouze F66F a počítá `1DA8+2×F66F`. Poslední word začíná na `11DC6` a končí na **`11DC7`**. Volnoběžný kód `157D6/157E6` používá báze `11DE0/11DEC` a šestibodovou osu `10673`. Ani při krajních vstupech nečte před bázi. |

U interpolovaných čtenářů končí záznam po načtení buněk. Následující aritmetický pomocník `C476` pracuje s těmito hodnotami a stavem interpolace v RAM. Jeho raw blok byl ověřen ve všech obrazech. [Dekódované instrukce diskrétních lookupů](../RE_2026-11-04/discrete_lookup_probe/selected_listing.tsv) · [Předchozí souhrn hranic](audit_zbyvajici_cteni.md)

## Přímé operandy, vypočtené báze a zbývající podklad

Sken ve čtyřech obrazech vyhledal přímé operandy s možným bajtovým i wordovým překryvem, indexované formy a literální báze do 48 bajtů před každým úsekem. Vzal v úvahu i shody nízkých 14 bitů, které by potřebovaly jiné mapování DPP. Tři překryvné kandidáty na `D5F2`, `151D2` a `4644` leží uvnitř jiné instrukce. Ze 18 dalších blízkých výskytů je 16 doložených bází sousedních lookupů s hranicí před mezerou. Zbylé dva na `1D666` a `1D66C` také leží uvnitř instrukce. Prověřená okna kódu jsou `00000–0FFFF`, `15000–17FFF` a `18800–1FFFF`. [Operandové shody a příslušné instrukční hranice](neprirazene_cteci_meze_raw.json)

Dříve doložená plošná kontrola obsahu ROM zahrnuje všechny tři úseky a pracuje s nimi jako se součástí společného rozsahu. Z takového čtení nelze odvodit samostatnou tabulku, osu ani použití v řízení motoru. [Doklad rozsahu plošné kontroly](../RE_2026-10-24/checksum_candidates.md)

Tím je uzavřená konkrétní kontrola sousedních bází a mezí indexů. Z dostupných obrazů nepřibyla další konkrétní stopa k motorovému čtenáři těchto úseků. Širší offline trasování skutečných datových adres přes nepřímá volání a změny DPP/EXTS zůstává možné, protože sken neřeší všechny vzdálené nebo za běhu složené ukazatele. Pro přiřazení nyní chybí důkaz funkčního čtenáře, například jiná varianta firmwaru s doloženým odkazem, definice kalibrací nebo záznam konkrétního čtení při běhu. Běžné měření otáček, směsi či času vstřiku samo adresu čtení neurčí.
