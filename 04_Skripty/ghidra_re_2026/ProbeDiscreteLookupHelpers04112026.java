//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeDiscreteLookupHelpers04112026 extends HeadlessScript {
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

    private void dumpBytes(StringBuilder out, long start, int size, String label) throws Exception {
        byte[] bytes = new byte[size];
        currentProgram.getMemory().getBytes(toAddr(start), bytes);
        out.append(String.format("\nBYTES %s at %06X len=%d\n", label, start, size));
        out.append(hx(bytes)).append('\n');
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

        long[] seeds = {0x1C4BA, 0x1C4E0, 0x1C50A, 0x1C532, 0x1C53E, 0x1C54A, 0x008C80};
        StringBuilder status = new StringBuilder();
        status.append("program=").append(currentProgram.getName()).append('\n');
        status.append("project_mode=read_only\n");
        status.append("analysis_mode=noanalysis; selected lookup helpers and call site only\n");
        status.append("DPP_context=UNKNOWN_NOT_INJECTED\n");
        StringBuilder listing = new StringBuilder("offset\thex\tdecode\tnote\trefs\n");

        for (long seed : seeds) {
            Address a = toAddr(seed);
            boolean already = getInstructionAt(a) != null;
            boolean ok = disassemble(a);
            status.append(String.format("seed=%06X already_instruction=%s disassemble=%s\n",
                seed, already, ok));
        }

        dumpRange(listing, 0x1C4A0, 0x1C565);
        dumpRange(listing, 0x008C76, 0x008CA4);
        dumpBytes(listing, 0x0086C, 9, "flat bytes at logical operand 0x086C; not DPP-resolved");
        dumpBytes(listing, 0x013BA, 8, "flat bytes at logical operand 0x13BA; not DPP-resolved");
        dumpBytes(listing, 0x1086C, 9, "raw candidate axis bytes at file offset 0x1086C if DPP0=4");
        dumpBytes(listing, 0x113BA, 8, "raw candidate table bytes at file offset 0x113BA if DPP0=4");

        for (long target : new long[]{0x1C4BA, 0x1C4E0, 0x1C50A,
                                      0x1C532, 0x1C53E, 0x1C54A}) {
            dumpRefs(listing, target, String.format("LOOKUP_HELPER_%06X", target));
        }

        Files.writeString(outDir.resolve("status.txt"), status.toString(), StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("selected_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        println(status.toString());
    }
}
