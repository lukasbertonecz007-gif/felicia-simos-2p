//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeRpmLimiterThresholds04112026 extends HeadlessScript {
    private static String hex(byte[] bytes) {
        StringBuilder out = new StringBuilder();
        for (byte b : bytes) out.append(String.format("%02X", b & 0xff));
        return out.toString();
    }

    private void dumpRange(StringBuilder out, long start, long end) throws Exception {
        out.append(String.format("\nRANGE %06X-%06X\noffset\thex\tdecode\trefs\n",
            start, end - 1));
        for (long p = start; p < end;) {
            Address a = toAddr(p);
            Instruction i = getInstructionAt(a);
            if (i == null) {
                out.append(String.format("%06X\t%02X\t.byte\t\n", p,
                    currentProgram.getMemory().getByte(a) & 0xff));
                p++;
            } else {
                out.append(String.format("%06X\t%s\t%s\t", p, hex(i.getBytes()), i));
                for (Reference ref : i.getReferencesFrom()) {
                    out.append(ref.getReferenceType()).append('@').append(ref.getToAddress()).append(',');
                }
                out.append('\n');
                p += i.getLength();
            }
        }
    }

    private void dumpRefs(StringBuilder out, long target, String label) {
        out.append("\nREFS TO ").append(label).append(" @ ")
            .append(String.format("%06X", target)).append('\n');
        for (Reference ref : getReferencesTo(toAddr(target))) {
            Instruction i = getInstructionAt(ref.getFromAddress());
            out.append(ref.getFromAddress()).append('\t').append(ref.getReferenceType()).append('\t')
                .append(i == null ? ".byte/unknown" : i.toString()).append('\n');
        }
    }

    @Override
    protected void run() throws Exception {
        if (getScriptArgs().length != 1) throw new IllegalArgumentException("output directory required");
        if (!currentProgram.getName().toLowerCase().contains("ok4326")) {
            throw new IllegalStateException("probe restricted to OK4326 reference project");
        }
        Path outDir = Path.of(getScriptArgs()[0]);
        Files.createDirectories(outDir);
        long[] seeds = {0xAEF2, 0xAEFC, 0xAFB6};
        StringBuilder status = new StringBuilder();
        status.append("program=").append(currentProgram.getName()).append('\n')
            .append("project_mode=read_only; probe disassembly is transient\n")
            .append("analysis_mode=noanalysis; only the two RPM-threshold windows are seeded\n")
            .append("DPP_context=UNKNOWN_NOT_INJECTED\n");
        StringBuilder seedLog = new StringBuilder("address\twas_instruction\tdisassemble_result\n");
        for (long seed : seeds) {
            Address a = toAddr(seed);
            boolean wasInstruction = getInstructionAt(a) != null;
            boolean decoded = disassemble(a);
            seedLog.append(String.format("%06X\t%s\t%s%n", seed, wasInstruction, decoded));
        }
        StringBuilder listing = new StringBuilder();
        dumpRange(listing, 0xAED0, 0xAFF0);
        dumpRange(listing, 0x4380, 0x4410);
        dumpRange(listing, 0x46A0, 0x4760);
        for (long target : new long[]{0x00DB, 0x00E1, 0xE002, 0xE24E,
                                      0xE2BE, 0xF68E, 0xF73E, 0xF740,
                                      0xF742, 0xF746, 0xFD36}) {
            dumpRefs(listing, target, String.format("DATA_%04X", target));
        }
        Files.writeString(outDir.resolve("seed_status.tsv"), seedLog.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("targeted_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("status.txt"), status.toString(), StandardCharsets.UTF_8);
        println(status.toString());
        println(seedLog.toString());
    }
}
