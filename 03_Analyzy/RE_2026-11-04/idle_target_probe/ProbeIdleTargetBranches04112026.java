//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeIdleTargetBranches04112026 extends HeadlessScript {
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

        long[] seeds = {0xA060, 0x156FC, 0x1575C, 0x1578E};
        StringBuilder status = new StringBuilder();
        status.append("program=").append(currentProgram.getName()).append('\n')
            .append("project_mode=read_only; probe disassembly is transient\n")
            .append("analysis_mode=noanalysis; only requested ranges seeded\n")
            .append("DPP_context=UNKNOWN_NOT_INJECTED\n")
            .append("BFLDL labels are retained as Ghidra text only; mask/data interpretation must use the primary ISA erratum.\n");
        StringBuilder seedLog = new StringBuilder("address\twas_instruction\tdisassemble_result\tfunction_before\n");
        for (long seed : seeds) {
            Address a = toAddr(seed);
            boolean wasInstruction = getInstructionAt(a) != null;
            Function before = getFunctionAt(a);
            boolean decoded = disassemble(a);
            seedLog.append(String.format("%06X\t%s\t%s\t%s%n", seed, wasInstruction, decoded,
                before == null ? "<none>" : before.getName()));
        }

        StringBuilder listing = new StringBuilder();
        dumpRange(listing, 0xA058, 0xA1C4);
        dumpRange(listing, 0x156F0, 0x15800);
        for (long address : new long[]{0xE0D0, 0xE0D2, 0xE0D8, 0xE0DA, 0xE0DC,
                                       0xE0DE, 0xE0E0, 0xE002, 0xE253, 0xFD18}) {
            dumpRefs(listing, address, String.format("RAM_%04X", address));
        }
        Files.writeString(outDir.resolve("seed_status.tsv"), seedLog.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("targeted_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("status.txt"), status.toString(), StandardCharsets.UTF_8);
        println(status.toString());
        println(seedLog.toString());
    }
}
