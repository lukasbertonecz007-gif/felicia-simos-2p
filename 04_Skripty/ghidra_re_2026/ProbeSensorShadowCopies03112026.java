//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeSensorShadowCopies03112026 extends HeadlessScript {
    private String hx(byte[] bytes) {
        StringBuilder out = new StringBuilder();
        for (byte value : bytes) out.append(String.format("%02X", value & 255));
        return out.toString();
    }

    private void dumpRange(StringBuilder out, long start, long end) throws Exception {
        out.append(String.format("\nRANGE %06X-%06X\n", start, end - 1));
        long p = start;
        while (p < end) {
            Address a = toAddr(p);
            Instruction i = getInstructionAt(a);
            if (i == null) {
                out.append(String.format("%06X\t%s\t.byte\n", p,
                    hx(new byte[]{currentProgram.getMemory().getByte(a)})));
                p++;
            } else {
                out.append(String.format("%06X\t%s\t%s", p, hx(i.getBytes()), i.toString()));
                for (Reference r : i.getReferencesFrom()) {
                    out.append("\t").append(r.getReferenceType()).append("@").append(r.getToAddress());
                }
                out.append('\n');
                p += i.getLength();
            }
        }
    }

    private void dumpRefs(StringBuilder out, long value, String label) {
        Address a = toAddr(value);
        out.append("\nREFS TO ").append(label).append(" @ ").append(a).append('\n');
        for (Reference r : getReferencesTo(a)) {
            Instruction i = getInstructionAt(r.getFromAddress());
            out.append(r.getFromAddress()).append('\t').append(r.getReferenceType());
            if (i != null) out.append('\t').append(i.toString());
            out.append('\n');
        }
    }

    @Override
    protected void run() throws Exception {
        if (getScriptArgs().length != 1) {
            throw new IllegalArgumentException("output directory required");
        }
        Path outDir = Path.of(getScriptArgs()[0]);
        Files.createDirectories(outDir);

        // Selected code-shaped regions found by raw little-endian RAM-address
        // clustering in the AC4329 table zone. No blind function seeding.
        long[] seeds = {0x194A6, 0x19C40, 0x19C50, 0x19C74, 0x19C98,
                        0x19CBE, 0x19E00, 0x198D0, 0x1A676, 0x1A796};
        StringBuilder status = new StringBuilder();
        status.append("program=").append(currentProgram.getName()).append('\n');
        status.append("project_mode=read_only\n");
        status.append("analysis_mode=noanalysis; only selected raw entries disassembled\n");
        status.append("DPP_context=UNKNOWN_NOT_INJECTED\n");
        StringBuilder listing = new StringBuilder();
        listing.append("offset\thex\tdecode\tnote\trefs\n");

        for (long seed : seeds) {
            Address a = toAddr(seed);
            boolean already = getInstructionAt(a) != null;
            boolean ok = disassemble(a);
            status.append(String.format("seed=%06X already_instruction=%s disassemble=%s\n",
                seed, already, ok));
        }

        // Dump only the raw code-shaped blocks and nearby repeated copies.
        dumpRange(listing, 0x19490, 0x19520);
        dumpRange(listing, 0x198B0, 0x19930);
        dumpRange(listing, 0x19C30, 0x19D60);
        dumpRange(listing, 0x19DF0, 0x19E90);
        dumpRange(listing, 0x1A650, 0x1A6A0);
        dumpRange(listing, 0x1A790, 0x1A7B0);
        for (long address : new long[]{0x194A6, 0x19C40, 0x19C50, 0x19C74,
                                       0x19C98, 0x19CBE, 0x19E00, 0x198D0,
                                       0x1A676, 0x1A796}) {
            dumpRefs(listing, address, String.format("SELECTED_ENTRY_%06X", address));
        }
        for (long address : new long[]{0xE252, 0xE253, 0xE254, 0xE258,
                                       0xE678, 0xE679, 0xE67A, 0xE67B,
                                       0xE67C, 0xE67D, 0xE40A, 0xE40B,
                                       0xE650, 0xE677, 0xE678}) {
            dumpRefs(listing, address, String.format("RAM_%04X", address));
        }

        Files.writeString(outDir.resolve("status.txt"), status.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("selected_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        println(status.toString());
    }
}
