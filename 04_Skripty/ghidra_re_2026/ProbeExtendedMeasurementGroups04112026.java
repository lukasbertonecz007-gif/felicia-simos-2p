//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeExtendedMeasurementGroups04112026 extends HeadlessScript {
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

    private void dumpRefs(StringBuilder out, long target, String label) {
        out.append("\nREFS TO ").append(label).append(" @ ").append(toAddr(target)).append('\n');
        for (Reference r : getReferencesTo(toAddr(target))) {
            Instruction i = getInstructionAt(r.getFromAddress());
            out.append(r.getFromAddress()).append('\t').append(r.getReferenceType());
            if (i != null) out.append('\t').append(i.toString());
            out.append('\n');
        }
    }

    @Override
    protected void run() throws Exception {
        if (getScriptArgs().length != 1) throw new IllegalArgumentException("output directory required");
        Path outDir = Path.of(getScriptArgs()[0]);
        Files.createDirectories(outDir);
        long[] seeds = {0x1909E, 0x19856, 0x19A2C, 0x19A9C, 0x19AC0,
                        0x19B56, 0x19BC8, 0x19BF2, 0x19C50, 0x19CBE};
        StringBuilder status = new StringBuilder();
        status.append("program=").append(currentProgram.getName()).append('\n');
        status.append("project_mode=read_only\nanalysis_mode=noanalysis; targeted group payloads only\n");
        status.append("DPP_context=UNKNOWN_NOT_INJECTED\n");
        status.append("BFLDL operand order is not interpreted from Ghidra labels.\n");
        StringBuilder listing = new StringBuilder("offset\thex\tdecode\tnote\trefs\n");
        for (long seed : seeds) {
            Address a = toAddr(seed);
            boolean already = getInstructionAt(a) != null;
            boolean ok = disassemble(a);
            status.append(String.format("seed=%06X already_instruction=%s disassemble=%s\n",
                seed, already, ok));
        }
        dumpRange(listing, 0x19090, 0x19120);
        dumpRange(listing, 0x19850, 0x19910);
        dumpRange(listing, 0x19A20, 0x19AE8);
        dumpRange(listing, 0x19B40, 0x19C20);
        dumpRange(listing, 0x19C40, 0x19D10);
        for (long target : new long[]{0x19A2C, 0x19A9C, 0x19AC0, 0x19B56,
                                      0x19BC8, 0x19BF2, 0x19C50, 0x19CBE}) {
            dumpRefs(listing, target, String.format("GROUP_ENTRY_%06X", target));
        }
        for (long target : new long[]{0xE0D0, 0xE0A8, 0xE275, 0xE25A,
                                      0xE044, 0xE0E8, 0xE24E, 0xE252,
                                      0xE253, 0xE254, 0xE67A, 0xE67B,
                                      0xE67C, 0xE67D}) {
            dumpRefs(listing, target, String.format("RAM_%04X", target));
        }
        Files.writeString(outDir.resolve("status.txt"), status.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("targeted_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        println(status.toString());
    }
}
