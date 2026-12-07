//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeKnockRetardMeasurement04112026 extends HeadlessScript {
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
        if (getScriptArgs().length != 1) {
            throw new IllegalArgumentException("output directory required");
        }
        Path outDir = Path.of(getScriptArgs()[0]);
        Files.createDirectories(outDir);

        long[] seeds = {0x5FCE, 0x5FE0, 0x5FEA, 0x5FFC, 0x601C,
                        0x16CA8, 0x16CE8, 0x19890, 0x19A9C, 0x19AC0};
        StringBuilder status = new StringBuilder();
        status.append("program=").append(currentProgram.getName()).append('\n');
        status.append("project_mode=read_only\n");
        status.append("analysis_mode=noanalysis; selected knock-retard/group paths only\n");
        status.append("DPP_context=UNKNOWN_NOT_INJECTED\n");
        StringBuilder listing = new StringBuilder("offset\thex\tdecode\tnote\trefs\n");

        for (long seed : seeds) {
            Address a = toAddr(seed);
            boolean already = getInstructionAt(a) != null;
            boolean ok = disassemble(a);
            status.append(String.format("seed=%06X already_instruction=%s disassemble=%s\n",
                seed, already, ok));
        }

        dumpRange(listing, 0x5FC0, 0x6040);
        dumpRange(listing, 0x16CA0, 0x16D20);
        dumpRange(listing, 0x19880, 0x19910);
        dumpRange(listing, 0x19A90, 0x19AF0);
        for (long target : new long[]{0x16CA8, 0x16CE8, 0x19A9C, 0x19AC0}) {
            dumpRefs(listing, target, String.format("CODE_%06X", target));
        }
        for (long target : new long[]{0xE2E9, 0xE2EA, 0xE2EB, 0xE2EC,
                                      0xF6A2, 0xF6A3, 0xF6A4, 0xF6A5,
                                      0xE67C, 0xE67D}) {
            dumpRefs(listing, target, String.format("RAM_%04X", target));
        }

        Files.writeString(outDir.resolve("status.txt"), status.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("targeted_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        println(status.toString());
    }
}
