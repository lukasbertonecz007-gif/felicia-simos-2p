// Bounded instruction-boundary probe on the existing own_0 Ghidra project.
// The caller must use -readOnly; all program changes are discarded.
//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeAuxCorrections20261103 extends HeadlessScript {
    private static String hex(byte[] bytes) {
        StringBuilder out = new StringBuilder();
        for (byte b : bytes) out.append(String.format("%02X", b & 0xff));
        return out.toString();
    }

    private byte[] bytesAt(Address address, int length) throws Exception {
        byte[] bytes = new byte[length];
        for (int i = 0; i < length; i++) bytes[i] = currentProgram.getMemory().getByte(address.add(i));
        return bytes;
    }

    private String refs(Instruction instruction) {
        StringBuilder out = new StringBuilder();
        if (instruction == null) return "";
        for (Reference ref : instruction.getReferencesFrom()) {
            if (out.length() != 0) out.append(',');
            out.append(ref.getReferenceType()).append('@').append(ref.getToAddress());
        }
        return out.toString();
    }

    private void dumpRange(StringBuilder output, String label, long start, long endExclusive)
            throws Exception {
        output.append("\n# ").append(label).append(" ")
            .append(String.format("%06X-%06X (end exclusive %06X)%n", start,
                endExclusive - 1, endExclusive));
        output.append("offset\thex\tdecode\trefs\n");
        long p = start;
        while (p < endExclusive) {
            Address address = toAddr(p);
            Instruction instruction = getInstructionAt(address);
            if (instruction == null) {
                output.append(String.format("%06X\t%02X\t.byte\t%n", p,
                    currentProgram.getMemory().getByte(address) & 0xff));
                p++;
            } else {
                byte[] raw = instruction.getBytes();
                output.append(String.format("%06X\t%s\t%s\t%s%n", p,
                    hex(raw), instruction, refs(instruction)));
                p += raw.length;
            }
        }
    }

    private void dumpHelperRefs(StringBuilder output, long target) {
        Address address = toAddr(target);
        output.append(String.format("\nTARGET %06X\n", target));
        output.append("from\ttype\tdecode\n");
        for (Reference reference : getReferencesTo(address)) {
            Address from = reference.getFromAddress();
            Instruction instruction = getInstructionAt(from);
            output.append(from).append('\t').append(reference.getReferenceType())
                .append('\t').append(instruction == null ? ".byte/unknown" : instruction.toString())
                .append('\n');
        }
    }

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) throw new IllegalArgumentException("output directory required");
        if (!"own_0.bin".equalsIgnoreCase(currentProgram.getName())) {
            throw new IllegalStateException("Probe is restricted to own_0.bin");
        }

        Path outputDir = Path.of(args[0]);
        Files.createDirectories(outputDir);
        long[] seeds = {0x4354, 0x7c54, 0x1534a, 0x1542a, 0x17018, 0x1c11a};
        StringBuilder seedLog = new StringBuilder(
            "seed\traw16\twas_instruction\tdisassemble_return\tdecode_after\tfunction_after\n");
        for (long seed : seeds) {
            Address address = toAddr(seed);
            Instruction before = getInstructionAt(address);
            boolean disassembled = disassemble(address);
            Instruction after = getInstructionAt(address);
            if (seed == 0x1c11a && after != null && getFunctionAt(address) == null) {
                createFunction(address, null);
            }
            Function function = getFunctionAt(address);
            seedLog.append(String.format("%06X\t%s\t%s\t%s\t%s\t%s%n",
                seed, hex(bytesAt(address, 16)), before != null, disassembled,
                after == null ? ".byte" : after.toString(),
                function == null ? "<none>" : function.getName()));
            println(String.format("SEED %06X disassemble=%s decode=%s", seed, disassembled,
                after == null ? ".byte" : after.toString()));
        }

        StringBuilder listing = new StringBuilder();
        // Include the exact requested focus windows, plus the immediate 11E9C
        // table-pointer/call sequence at 0x43BE so its target is visible.
        dumpRange(listing, "11E9C_table_pointer_context", 0x43be, 0x43d0);
        dumpRange(listing, "requested_43DE_43FA", 0x43de, 0x43fb);
        dumpRange(listing, "requested_7C54_7C70", 0x7c54, 0x7c71);
        dumpRange(listing, "requested_1534A_15376", 0x1534a, 0x15377);
        dumpRange(listing, "requested_1542A_1545A", 0x1542a, 0x1545b);
        dumpRange(listing, "requested_17018_1703E", 0x17018, 0x1703f);
        dumpRange(listing, "requested_1C11A_1C132", 0x1c11a, 0x1c133);

        StringBuilder helperRefs = new StringBuilder("Raw Ghidra references; DPP remains unknown.\n");
        for (long target : new long[]{0x1c106, 0x1c11a, 0x1c264, 0x1c2b4,
                0x1c354, 0x1c3a8, 0x1c3c4, 0x1c3de}) {
            dumpHelperRefs(helperRefs, target);
        }

        Files.writeString(outputDir.resolve("seed_status.tsv"), seedLog.toString(),
            StandardCharsets.UTF_8);
        Files.writeString(outputDir.resolve("selected_listing.tsv"), listing.toString(),
            StandardCharsets.UTF_8);
        Files.writeString(outputDir.resolve("helper_callers.tsv"), helperRefs.toString(),
            StandardCharsets.UTF_8);
        String status = "program=" + currentProgram.getName()
            + "\nlanguage=" + currentProgram.getLanguageID()
            + "\ncompiler=" + currentProgram.getCompilerSpec().getCompilerSpecID()
            + "\nproject_mode=read_only_expected_from_command\n"
            + "DPP_context=UNKNOWN_NOT_INJECTED\n"
            + "hardware_access=false\n";
        Files.writeString(outputDir.resolve("status.txt"), status, StandardCharsets.UTF_8);
        println(status);
    }
}
