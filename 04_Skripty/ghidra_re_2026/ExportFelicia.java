// Export raw evidence. Decompiled expressions are tool output, not ground truth.
//@category C166.Felicia
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ExportFelicia extends HeadlessScript {
    private static String hx(byte[] values) {
        StringBuilder s = new StringBuilder();
        for (byte v: values) s.append(String.format("%02X", v & 255));
        return s.toString();
    }
    private void save(Path dir, String name, String text) throws Exception {
        Files.writeString(dir.resolve(name), text, StandardCharsets.UTF_8);
    }
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) throw new IllegalArgumentException("output directory required");
        Path dir = Path.of(args[0]);
        Files.createDirectories(dir);
        StringBuilder listing = new StringBuilder("offset\thex\tdecode\trefs\n");
        StringBuilder probes = new StringBuilder();
        int count = 0;
        for (long p = 0; p < 0x20000;) {
            Address a = toAddr(p);
            Instruction ins = getInstructionAt(a);
            byte[] raw;
            String decoded;
            StringBuilder refs = new StringBuilder();
            if (ins == null) {
                raw = new byte[]{currentProgram.getMemory().getByte(a)};
                decoded = ".byte";
            } else {
                raw = ins.getBytes();
                decoded = ins.toString();
                for (Reference r: ins.getReferencesFrom()) {
                    if (refs.length() != 0) refs.append(',');
                    refs.append(r.getReferenceType()).append('@').append(r.getToAddress());
                }
                count++;
            }
            String row = String.format("%06X\t%s\t%s\t%s\n", p, hx(raw), decoded, refs);
            listing.append(row);
            if ((p >= 0x4100 && p < 0x4310) || (p >= 0x1c2b4 && p < 0x1c550)
                || (p >= 0x17a98 && p < 0x17abc) || (p >= 0x86e0 && p < 0x8740)
                || (p >= 0x93c0 && p < 0x9460) || (p >= 0x9700 && p < 0x9780)
                || (p >= 0xa180 && p < 0xa1e0)) probes.append(row);
            p += raw.length;
        }
        save(dir, "listing.tsv", listing.toString());
        save(dir, "selected_instructions.tsv", probes.toString());
        StringBuilder functions = new StringBuilder("entry\tname\tbody\n");
        FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
        while (it.hasNext()) {
            Function f = it.next();
            functions.append(f.getEntryPoint()).append('\t').append(f.getName())
                .append('\t').append(f.getBody()).append('\n');
        }
        save(dir, "functions.tsv", functions.toString());
        DecompInterface decompiler = new DecompInterface();
        StringBuilder c = new StringBuilder("UNVERIFIED decompiler output. DPP unknown; no peripheral model.\n");
        if (decompiler.openProgram(currentProgram)) {
            try {
                for (long entry: new long[]{0x1c2b4, 0x1c354, 0x1c3a8, 0x1c42c, 0x1c476, 0x1c498}) {
                    Function f = getFunctionAt(toAddr(entry));
                    c.append(String.format("\n===== %06X =====\n", entry));
                    if (f == null) {c.append("NO_FUNCTION\n"); continue;}
                    DecompileResults result = decompiler.decompileFunction(f, 30, monitor);
                    if (result.decompileCompleted() && result.getDecompiledFunction() != null)
                        c.append(result.getDecompiledFunction().getC()).append('\n');
                    else c.append("FAILED: ").append(result.getErrorMessage()).append('\n');
                }
            } finally {decompiler.dispose();}
        } else c.append("OPEN_FAILED ").append(decompiler.getLastMessage());
        save(dir, "decompiled_UNVERIFIED.c.txt", c.toString());
        String status = "program=" + currentProgram.getName()
            + "\nlanguage=" + currentProgram.getLanguageID()
            + "\ncompiler=" + currentProgram.getCompilerSpec().getCompilerSpecID()
            + "\nanalysis_timed_out=" + analysisTimeoutOccurred()
            + "\ninstruction_count=" + count
            + "\nDPP_context=UNKNOWN_NOT_INJECTED\n"
            + "device_model=C167CR_core_variant_not_confirmed_for_this_hardware\n";
        save(dir, "status.txt", status);
        println(status);
    }
}
