#!/usr/bin/env python3
"""Offline raw-byte and C166 word-arithmetic audit for file offset 0x2CC0.

This script only reads the three EPROM images and the auxiliary analysis JSON.
It writes a JSON result and a short Markdown report under 03_Analyzy/RE-2026-11-03.
No ROM image is written or modified.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "03_Analyzy" / "RE_2026-11-03"
OUT_JSON = OUT_DIR / "phase_fraction_checks.json"
OUT_MD = OUT_DIR / "phase_fraction_checks.md"
AUX_PATH = OUT_DIR / "aux_corrections.json"
OWN_PATH = ROOT / "01_Originalni_dumpy" / "AM27C010@PLCC32(0).BIN"
AC_PATH = next(
    p for p in (ROOT / "01_Originalni_dumpy").glob("*.BIN")
    if "5WP4329 06" in p.name
)
OK_PATH = ROOT / "02_Stazene_podklady" / "OKSkodn___S.4326"

EXPECTED_SHA256 = {
    "own_5WP4326": "67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06",
    "OK4326": "C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7",
    "AC4329": "5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056",
}

U16_MASK = 0xFFFF
REGION_START = 0x2CC0
REGION_END_EXCLUSIVE = 0x2D10

# Raw instruction boundaries and byte sequences are checked against each BIN.
# The mnemonic text is an interpretation of the C166 opcode formats, not an
# imported disassembler result.
INSTRUCTIONS = [
    (0x2CC0, "E6 F4 00 80", "MOV R4,#0x8000"),
    (0x2CC4, "F2 F5 C0 F7", "MOV R5,[F7C0]"),
    (0x2CC8, "1B 54", "MULU R5,R4"),
    (0x2CCA, "F2 F5 0E FE", "MOV R5,[FE0E] (MDL)"),
    (0x2CCE, "5C 15", "SHL R5,#1"),
    (0x2CD0, "16 06 00 00", "ADDC [FE0C],#0 (MDH)"),
    (0x2CD4, "F2 F4 0C FE", "MOV R4,[FE0C] (MDH)"),
    (0x2CD8, "F6 F4 76 F7", "MOV [F776],R4"),
    (0x2CDC, "F2 F4 C0 F7", "MOV R4,[F7C0]"),
    (0x2CE0, "E6 F5 FF 00", "MOV R5,#0x00FF"),
    (0x2CE4, "20 56", "SUB R5,R6"),
    (0x2CE6, "1B 54", "MULU R5,R4"),
    (0x2CE8, "F2 FA 0C FE", "MOV R10,[FE0C] (MDH)"),
    (0x2CEC, "F2 F5 0E FE", "MOV R5,[FE0E] (MDL)"),
    (0x2CF0, "E6 F4 80 00", "MOV R4,#0x0080"),
    (0x2CF4, "1B 54", "MULU R5,R4"),
    (0x2CF6, "EC 06", "PUSH MDH"),
    (0x2CF8, "EC 07", "PUSH MDL"),
    (0x2CFA, "1B A4", "MULU R10,R4"),
    (0x2CFC, "FC F5", "POP R5"),
    (0x2CFE, "FC FA", "POP R10"),
    (0x2D00, "5C 15", "SHL R5,#1"),
    (0x2D02, "12 FA 0E FE", "ADDC R10,[FE0E] (MDL)"),
    (0x2D06, "F2 F5 76 F7", "MOV R5,[F776]"),
    (0x2D0A, "20 5A", "SUB R5,R10"),
    (0x2D0C, "F6 F5 6E F7", "MOV [F76E],R5"),
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def mul_u16(left: int, right: int) -> tuple[int, int]:
    """C166 MULU: unsigned 16x16 -> MDH:MDL, with GPR operands unchanged."""
    product = (left & U16_MASK) * (right & U16_MASK)
    return (product >> 16) & U16_MASK, product & U16_MASK


def shl_one(value: int) -> tuple[int, int]:
    """One C166 SHL cycle: old bit 15 becomes C; the word shifts left."""
    value &= U16_MASK
    carry = (value >> 15) & 1
    return (value << 1) & U16_MASK, carry


def addc_u16(destination: int, source: int, carry_in: int) -> tuple[int, int]:
    total = (destination & U16_MASK) + (source & U16_MASK) + (carry_in & 1)
    return total & U16_MASK, (total >> 16) & 1


def execute_raw_word_model(d_word: int, r6_byte: int) -> dict[str, int]:
    """Model only the raw register operations in 0x2CC0–0x2D0F."""
    d = d_word & U16_MASK
    r6 = r6_byte & 0xFF
    r4 = 0x8000
    r5 = d
    mdh, mdl = mul_u16(r5, r4)
    r5 = mdl
    r5, carry = shl_one(r5)
    mdh, _ = addc_u16(mdh, 0, carry)
    f776 = mdh & U16_MASK

    r4 = d
    r5 = (0x00FF - r6) & U16_MASK
    a = r5
    mdh, mdl = mul_u16(r5, r4)
    r10 = mdh
    r5 = mdl

    r4 = 0x0080
    saved_mdh, saved_mdl = mul_u16(r5, r4)
    # PUSH MDH followed by PUSH MDL; POP is last-in-first-out.
    software_stack = [saved_mdh, saved_mdl]
    mdh, mdl = mul_u16(r10, r4)
    r5 = software_stack.pop()
    r10 = software_stack.pop()
    r5, carry = shl_one(r5)
    r10, _ = addc_u16(r10, mdl, carry)

    quotient_candidate = r10
    r5 = f776
    r5 = (r5 - r10) & U16_MASK
    f76e = r5
    return {
        "D_u16": d,
        "R6_u8": r6,
        "A_255_minus_R6": a,
        "F776_ceil_D_over_2": f776,
        "Q_from_MULU_SHL_ADDC": quotient_candidate,
        "F76E_u16": f76e,
    }


def algebraic_candidate(d: int, a: int) -> tuple[int, int]:
    """Candidate only: ceil(D/2), round-half-up(A*D/512)."""
    ceil_half_d = (d + 1) // 2
    rounded_product = (a * d + 0x100) // 0x200
    return ceil_half_d, rounded_product


def main() -> None:
    if not AUX_PATH.is_file():
        raise FileNotFoundError(AUX_PATH)
    aux = json.loads(AUX_PATH.read_text(encoding="utf-8"))
    image_paths = {
        "own_5WP4326": OWN_PATH,
        "OK4326": OK_PATH,
        "AC4329": AC_PATH,
    }
    images = {name: path.read_bytes() for name, path in image_paths.items()}
    before = {
        name: {"path": rel(path), "length_bytes": len(images[name]), "sha256": sha256(images[name])}
        for name, path in image_paths.items()
    }
    for name, image in images.items():
        if len(image) != 0x20000:
            raise RuntimeError(f"{name}: expected 131072-byte EPROM")
        if before[name]["sha256"] != EXPECTED_SHA256[name]:
            raise RuntimeError(f"{name}: input hash differs from the audited source hash")

    raw_regions: dict[str, dict[str, Any]] = {}
    expected_code = b"".join(bytes.fromhex(raw_hex) for _, raw_hex, _ in INSTRUCTIONS)
    if len(expected_code) != REGION_END_EXCLUSIVE - REGION_START:
        raise RuntimeError("Instruction manifest does not cover exactly 0x2CC0–0x2D0F")
    for name, image in images.items():
        actual = image[REGION_START:REGION_END_EXCLUSIVE]
        if actual != expected_code:
            raise RuntimeError(f"{name}: raw instruction bytes differ from manifest")
        instruction_rows = []
        for offset, raw_hex, mnemonic in INSTRUCTIONS:
            raw = bytes.fromhex(raw_hex)
            if image[offset : offset + len(raw)] != raw:
                raise RuntimeError(f"{name}: instruction byte mismatch at 0x{offset:05X}")
            instruction_rows.append({
                "offset": offset,
                "offset_hex": f"0x{offset:05X}",
                "raw_hex": raw.hex(" ").upper(),
                "annotated_operation": mnemonic,
            })
        raw_regions[name] = {
            "start_inclusive": REGION_START,
            "start_hex": f"0x{REGION_START:05X}",
            "end_exclusive": REGION_END_EXCLUSIVE,
            "end_exclusive_hex": f"0x{REGION_END_EXCLUSIVE:05X}",
            "length_bytes": len(actual),
            "sha256": sha256(actual),
            "raw_hex": actual.hex(" ").upper(),
            "matches_manifest_exactly": True,
            "instruction_steps": instruction_rows,
        }

    d_edges = [
        *range(0x00, 0x10),
        0x001F, 0x0020, 0x003F, 0x0040, 0x007F, 0x0080, 0x0081,
        0x00FF, 0x0100, 0x0101, 0x01FF, 0x0200, 0x0201,
        0x03FF, 0x0400, 0x7FFE, 0x7FFF, 0x8000, 0x8001,
        0xFFFE, 0xFFFF, 0x1234, 0x5555, 0xAAAA,
    ]
    if len(d_edges) != 40 or len(set(d_edges)) != 40:
        raise RuntimeError("Unexpected D boundary set")
    r6_values = list(range(256))
    mismatches: list[dict[str, Any]] = []
    f776_mismatch_count = 0
    quotient_mismatch_count = 0
    final_mismatch_count = 0
    max_product = 0
    carry_counts = {"first_shift_carry": 0, "second_shift_carry": 0}
    samples_by_key = {
        (0x0000, 0x00), (0x0001, 0x00), (0x00FF, 0xFE),
        (0x0100, 0xFE), (0x0101, 0xFE), (0x0200, 0x00),
        (0x7FFF, 0x7F), (0x8000, 0x7F), (0xFFFF, 0x00),
        (0xFFFF, 0xFF),
    }
    edge_samples: dict[str, Any] = {}
    case_count = 0
    for d in d_edges:
        for r6 in r6_values:
            case_count += 1
            a = 0xFF - r6
            model = execute_raw_word_model(d, r6)
            expected_f776 = (d + 1) // 2
            expected_q = (a * d + 0x100) // 0x200
            expected_f76e = (expected_f776 - expected_q) & U16_MASK
            max_product = max(max_product, a * d)
            if model["F776_ceil_D_over_2"] != expected_f776:
                f776_mismatch_count += 1
            if model["Q_from_MULU_SHL_ADDC"] != expected_q:
                quotient_mismatch_count += 1
            if model["F76E_u16"] != expected_f76e:
                final_mismatch_count += 1
                if len(mismatches) < 20:
                    mismatches.append({
                        "D": d, "R6": r6, "A": a,
                        "model_F76E": model["F76E_u16"],
                        "algebra_F76E": expected_f76e,
                    })
            if (d, r6) in samples_by_key:
                edge_samples[f"D=0x{d:04X},R6=0x{r6:02X},A=0x{a:02X}"] = {
                    **model,
                    "algebra_F776": expected_f776,
                    "algebra_round_half_up_A_times_D_over_512": expected_q,
                    "algebra_F76E_u16": expected_f76e,
                    "matches": (
                        model["F776_ceil_D_over_2"] == expected_f776
                        and model["Q_from_MULU_SHL_ADDC"] == expected_q
                        and model["F76E_u16"] == expected_f76e
                    ),
                }
    if case_count != 40 * 256:
        raise RuntimeError("Unexpected arithmetic case count")

    # Explicit half-rounding boundary witnesses: A*D = 255, 256, 257.
    rounding_witnesses = []
    for d, r6 in [(255, 254), (256, 254), (257, 254)]:
        model = execute_raw_word_model(d, r6)
        a = 255 - r6
        product = a * d
        q = (product + 0x100) // 0x200
        rounding_witnesses.append({
            "D": d, "R6": r6, "A": a, "A_times_D": product,
            "remainder_mod_512": product % 512,
            "rounded_quotient": q,
            "F776": model["F776_ceil_D_over_2"],
            "F76E": model["F76E_u16"],
            "matches": model["Q_from_MULU_SHL_ADDC"] == q,
        })

    after = {}
    for name, path in image_paths.items():
        data = path.read_bytes()
        after[name] = {"length_bytes": len(data), "sha256": sha256(data)}
    sources_unchanged = all(
        before[name]["length_bytes"] == after[name]["length_bytes"]
        and before[name]["sha256"] == after[name]["sha256"]
        for name in before
    )
    if not sources_unchanged:
        raise RuntimeError("An input BIN changed during the arithmetic audit")

    report = {
        "title": "C166 raw-word arithmetic audit at file offset 0x2CC0",
        "date": "2026-11-03",
        "scope": "Byte-faithful local model of the 26-instruction span; no hardware/ECU execution and no physical-unit assignment.",
        "inputs": {
            name: {
                **before[name],
                "sha256_after": after[name]["sha256"],
                "unchanged": before[name]["sha256"] == after[name]["sha256"],
            }
            for name in before
        },
        "raw_region": {
            "description": "complete instruction span including the store at 0x2D0C",
            "start_inclusive": REGION_START,
            "start_hex": f"0x{REGION_START:05X}",
            "end_exclusive": REGION_END_EXCLUSIVE,
            "end_exclusive_hex": f"0x{REGION_END_EXCLUSIVE:05X}",
            "length_bytes": REGION_END_EXCLUSIVE - REGION_START,
            "byte_identical_across_all_three_images": (
                len({raw_regions[n]["sha256"] for n in raw_regions}) == 1
            ),
            "per_image": raw_regions,
            "instruction_semantics_basis": [
                "C166 opcode formats for MULU, SHL, ADDC, MOV, PUSH and POP",
                "C166 MULU uses unsigned 16x16 input and writes a 32-bit MDH:MDL result",
                "C166 SHL by one places the shifted-out MSB in carry",
                "C166 ADDC computes destination + source + carry-in modulo 16 bits",
            ],
        },
        "register_model": {
            "D_source": "u16 word read from F7C0",
            "R6_test_domain": "all 256 byte values 0..255",
            "A_relation": "A = (0x00FF - R6) mod 0x10000; for byte R6 this is 0..255",
            "MDH_address": "FE0C",
            "MDL_address": "FE0E",
            "F776_store": "ceil(D/2), formed by MULU(D,0x8000), SHL MDL,#1 and ADDC MDH,#0",
            "product": "P = A * D, full unsigned 32-bit result in MDH:MDL",
            "R4_alias_note": "MULU leaves GPR operands unchanged; after MOV R4,#0x80, R4 remains 0x80 for both scaling multiplies.",
            "stack_note": "PUSH MDH then PUSH MDL; POP R5 then POP R10 restores low then high halves of the saved low-word-times-0x80 product.",
            "quotient_model": "round_half_up(P/512) = floor((P + 256)/512)",
            "F76E_model": "(ceil(D/2) - round_half_up(A*D/512)) mod 65536",
            "MDU_interrupts": "MULU is interruptable per manual; this model does not simulate interrupt interleaving or peripheral state.",
        },
        "test_suite": {
            "D_values_hex": [f"0x{x:04X}" for x in d_edges],
            "D_value_count": len(d_edges),
            "R6_values_tested": "0x00..0xFF, all 256 values",
            "case_count": case_count,
            "cases_are_exhaustive_over_all_D_words": False,
            "f776_mismatch_count": f776_mismatch_count,
            "quotient_mismatch_count": quotient_mismatch_count,
            "f76e_mismatch_count": final_mismatch_count,
            "first_mismatches": mismatches,
            "max_A_times_D": max_product,
            "edge_samples": edge_samples,
            "rounding_boundary_witnesses": rounding_witnesses,
            "all_checked_cases_pass": (
                f776_mismatch_count == 0
                and quotient_mismatch_count == 0
                and final_mismatch_count == 0
                and all(s["matches"] for s in edge_samples.values())
                and all(s["matches"] for s in rounding_witnesses)
            ),
        },
        "related_helper_context_only": {
            "C11A": {
                "formula_nonzero_divisor": aux["helper_01_C11A"]["formula_nonzero_divisor"],
                "engineering_units": "UNPROVEN",
                "nominal_milliseconds": False,
                "note": "Separate audited helper; not used to assign units to F76E.",
            }
        },
        "source_integrity_before_after": {
            "all_three_BINs_unchanged": sources_unchanged,
        },
        "semantic_status": "UNPROVEN",
        "engineering_units": "UNPROVEN",
        "angle_degrees_assigned": False,
        "timer_period_assumed": False,
        "engine_or_hardware_emulated": False,
        "limits": [
            "This verifies the decoded word operations and their arithmetic for the stated test domain; it is not a physical CPU run.",
            "The sample sweep checks every byte R6 for 40 selected u16 D values, not every possible D word.",
            "No relationship to degrees, crank angle, milliseconds, timer period, spark, or an injector is inferred.",
            "The C11A calculation is separately described as raw arithmetic; it is not treated as a nominal-millisecond conversion.",
        ],
        "sources": [
            {
                "title": "Infineon C166 Family Instruction Set Manual V2.0",
                "url": "https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf",
                "used_for": [
                    "MULU unsigned 16x16 and MD result behavior",
                    "SHL carry behavior",
                    "ADDC destination+source+carry behavior",
                ],
            },
            {
                "title": "Siemens/Infineon C167 Derivatives User's Manual",
                "url": "https://community.infineon.com/gfawx74859/attachments/gfawx74859/LegacyMicrocontrollers/6434/1/2594108.pdf",
                "used_for": ["C167 SFR mapping for MDH/MDL"],
            },
        ],
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    md = [
        "# Aritmetický audit raw instrukcí na offsetu 0x2CC0",
        "",
        f"Datum: 3. 11. 2026. Zkontroloval jsem souvislých {REGION_END_EXCLUSIVE-REGION_START} bajtů do 0x2D0F včetně ve všech třech 128KiB obrazech. Kódové bajty jsou ve vlastním 5WP4326, OK4326 a AC4329 totožné; SHA-256 řezu: {next(iter(raw_regions.values()))['sha256']}.",
        "",
        f"Model přesně simuluje raw word operace C166 pro {case_count:,} případů: 40 vybraných hodnot D přes celé u16 hranice a 256 všech hodnot R6 v rozsahu byte. Neshody s algebraickým kandidátem: F776 {f776_mismatch_count}, mezivýsledek Q {quotient_mismatch_count}, F76E {final_mismatch_count}.",
        "",
        "## Ověřená algebra pro testovaný rozsah",
        "",
        "- A = 255 − R6 pro byte R6.",
        "- F776 = ceil(D / 2), vytvořeno prvním MULU, SHL a ADDC.",
        "- Q = floor((A × D + 256) / 512), tedy celočíselné zaokrouhlení half-up z A×D/512.",
        "- F76E = (ceil(D/2) − Q) mod 65536.",
        "",
        "Příklad hranice zaokrouhlení: A×D = 255 dává Q=0; 256 dává Q=1; 257 dává Q=1. Model obsahuje přímý průchod MDH/MDL a stackem: uloží výsledek low×0x80, spočítá high×0x80 a obnoví MDL do R5 a MDH do R10. R4 zůstává 0x80 napříč MULU, protože MULU GPR operand nemění.",
        "",
        "## Hranice interpretace",
        "",
        "To potvrzuje aritmetickou funkci tohoto úseku raw kódu, ne fyzickou jednotku. Není přiřazen úhel, stupně, doba v ms ani perioda timeru. C11A je oddělený helper s nově ověřenou raw formulí; tato kontrola z něj nedělá nominal-millisecond převod. Není to fyzická CPU/ECU emulace a neřeší přerušení, takt, periferie ani skutečný chod motoru.",
        "",
        "Raw bajty, jednotlivé instrukční hranice, vstupní SHA, D testovací sada, okrajové příklady, limity a primární manuály jsou v phase_fraction_checks.json.",
        "",
        "Zdroje: [Infineon C166 Family Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf) a [Siemens/Infineon C167 Derivatives User's Manual](https://community.infineon.com/gfawx74859/attachments/gfawx74859/LegacyMicrocontrollers/6434/1/2594108.pdf).",
        "",
    ]
    OUT_MD.write_text("\n".join(md), encoding="utf-8", newline="\n")
    print(
        json.dumps(
            {
                "json": str(OUT_JSON.resolve()),
                "markdown": str(OUT_MD.resolve()),
                "test_cases": case_count,
                "mismatches": {
                    "F776": f776_mismatch_count,
                    "Q": quotient_mismatch_count,
                    "F76E": final_mismatch_count,
                },
                "raw_region_identical_all_three": report["raw_region"][
                    "byte_identical_across_all_three_images"
                ],
                "sources_unchanged": sources_unchanged,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
