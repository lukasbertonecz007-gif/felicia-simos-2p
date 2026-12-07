//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeLimiterStateConsumers04112026 extends HeadlessScript {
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
        long[] seeds = {0x1fb6, 0x1ff6, 0x203a, 0x208c, 0x20d4, 0x20d8,
                        0x211c, 0x21f4, 0x2234, 0x2278, 0x22ca, 0x2312,
                        0x2316, 0x235a};
        StringBuilder status = new StringBuilder();
        status.append("program=").append(currentProgram.getName()).append('\n')
            .append("project_mode=read_only; probe disassembly is transient\n")
            .append("analysis_mode=noanalysis; only six state-branch pairs and CC compare handlers seeded\n")
            .append("DPP_context=UNKNOWN_NOT_INJECTED\n")
            .append("Low bitoff operands are interpreted using the recorded C166 bit-address erratum.\n");
        StringBuilder seedLog = new StringBuilder("address\twas_instruction\tdisassemble_result\n");
        for (long seed : seeds) {
            Address a = toAddr(seed);
            boolean wasInstruction = getInstructionAt(a) != null;
            boolean decoded = disassemble(a);
            seedLog.append(String.format("%06X\t%s\t%s%n", seed, wasInstruction, decoded));
        }
        StringBuilder listing = new StringBuilder();
        dumpRange(listing, 0x1fae, 0x2010);
        dumpRange(listing, 0x2030, 0x20b0);
        dumpRange(listing, 0x20d0, 0x2130);
        dumpRange(listing, 0x21ec, 0x2258);
        dumpRange(listing, 0x226c, 0x22f0);
        dumpRange(listing, 0x230c, 0x2388);
        for (long target : new long[]{0xFD68, 0xFD16, 0xF740, 0xF742,
                                      0xFE52, 0xFE80, 0xFE86, 0xFFC8}) {
            dumpRefs(listing, target, String.format("RAM_OR_SFR_%04X", target));
        }
        Files.writeString(outDir.resolve("state_seed_status.tsv"), seedLog.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("state_targets_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("state_probe_status.txt"), status.toString(), StandardCharsets.UTF_8);
        println(status.toString());
        println(seedLog.toString());
    }
}
