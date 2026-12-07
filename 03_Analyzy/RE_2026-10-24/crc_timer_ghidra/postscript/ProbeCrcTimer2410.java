//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;

/**
 * Read-only second-decoder probe. Ghidra project changes are discarded by
 * analyzeHeadless -readOnly; all exported evidence goes to the supplied new
 * output directory. Functions are seeded only at four known code entries.
 */
public class ProbeCrcTimer2410 extends HeadlessScript {
    private static final long IMAGE_SIZE = 0x20000;

    private String hex(byte[] bytes) {
        StringBuilder result = new StringBuilder(bytes.length * 2);
        for (byte value : bytes) result.append(String.format("%02X", value & 0xff));
        return result.toString();
    }

    private String instructionStatus(Instruction instruction) throws Exception {
        if (instruction == null) return "NONE";
        return hex(instruction.getBytes()) + "\t" + instruction.toString();
    }

    private void writeFullImage(Path out) throws Exception {
        byte[] bytes = new byte[(int) IMAGE_SIZE];
        currentProgram.getMemory().getBytes(toAddr(0), bytes);
        Files.write(out.resolve("AC4329_ghidra_memory_export.bin"), bytes);
    }

    private void decodeEntry(long address, String name, StringBuilder status) throws Exception {
        Address entry = toAddr(address);
        boolean decoded = false;
        String functionResult = "NONE";
        try {
            decoded = disassemble(entry);
            Function function = getFunctionAt(entry);
            if (function == null) function = createFunction(entry, name);
            functionResult = function == null ? "CREATE_FAILED" : function.getName();
        } catch (Exception e) {
            functionResult = "ERROR:" + e.getClass().getSimpleName() + ":" + e.getMessage();
        }
        status.append(String.format("%06X\t%s\t%s\t%s\n", address, decoded, functionResult,
            instructionStatus(currentProgram.getListing().getInstructionAt(entry))));
    }

    private void decodeInstructionOnly(long address, StringBuilder status) throws Exception {
        Address target = toAddr(address);
        Listing listing = currentProgram.getListing();
        Instruction containing = listing.getInstructionContaining(target);
        Instruction exact = listing.getInstructionAt(target);
        String before = containing == null ? "NONE" : String.format("%06X\t%s",
            containing.getMinAddress().getOffset(), instructionStatus(containing));
        String seedAction = "NOT_NEEDED";
        if (exact == null && containing == null) {
            try {
                seedAction = disassemble(target) ? "DISASSEMBLED_NO_FUNCTION" : "DISASSEMBLE_RETURNED_FALSE";
            } catch (Exception e) {
                seedAction = "ERROR:" + e.getClass().getSimpleName() + ":" + e.getMessage();
            }
        }
        exact = listing.getInstructionAt(target);
        containing = listing.getInstructionContaining(target);
        String after = containing == null ? "NONE" : String.format("%06X\t%s",
            containing.getMinAddress().getOffset(), instructionStatus(containing));
        String boundary = exact != null ? "INSTRUCTION_START"
            : (containing != null ? "INSIDE_INSTRUCTION" : "UNDECODED");
        status.append(String.format("%06X\t%s\t%s\t%s\t%s\t%s\n", address, boundary,
            seedAction, before, exact == null ? "NONE" : instructionStatus(exact), after));
    }

    private void dumpRange(StringBuilder out, long start, long end) throws Exception {
        Listing listing = currentProgram.getListing();
        long position = start;
        while (position < end) {
            Address address = toAddr(position);
            Instruction instruction = listing.getInstructionAt(address);
            if (instruction != null) {
                byte[] bytes = instruction.getBytes();
                out.append(String.format("%06X\t%s\t%s\n", position, hex(bytes), instruction.toString()));
                position += bytes.length;
                continue;
            }
            Instruction containing = listing.getInstructionContaining(address);
            if (containing != null) {
                out.append(String.format("%06X\t\tINSIDE %06X\t%s\n", position,
                    containing.getMinAddress().getOffset(), containing.toString()));
                position++;
                continue;
            }
            byte raw = currentProgram.getMemory().getByte(address);
            out.append(String.format("%06X\t%02X\t.byte\n", position, raw & 0xff));
            position++;
        }
    }

    @Override
    protected void run() throws Exception {
        if (getScriptArgs().length != 1) throw new IllegalArgumentException("output directory required");
        Path out = Path.of(getScriptArgs()[0]);
        Files.createDirectories(out);

        StringBuilder functionStatus = new StringBuilder("entry\tdisassemble\tfunction\tentry_listing\n");
        long[] codeEntries = {
            0x16A5A, // direct caller target in code at 0x071BE
            0x16C76, // byte-update helper call target in code at 0x16C36
            0x01F86, // timer IRQ handler boundary after RETI at 0x01F84
            0x021C4  // timer IRQ handler boundary after RETI at 0x021C2
        };
        String[] names = {"PROBE_CRC_CHECK", "PROBE_CRC16_BYTE", "PROBE_TIMER_IRQ_1F86", "PROBE_TIMER_IRQ_21C4"};
        for (int i = 0; i < codeEntries.length; i++) decodeEntry(codeEntries[i], names[i], functionStatus);

        StringBuilder boundaryStatus = new StringBuilder(
            "offset\tboundary\tseed_action\tbefore\texact_instruction\tafter\n");
        // Do not create functions at 0x1744E or 0x1746A. Probe them only as
        // instruction starts after the preceding RETS/known instruction.
        for (long address : new long[]{0x17434, 0x17436, 0x1744C, 0x1744E, 0x17452,
                                        0x1745A, 0x17464, 0x17466, 0x1746A, 0x1746E, 0x17472}) {
            decodeInstructionOnly(address, boundaryStatus);
        }

        StringBuilder listing = new StringBuilder("offset\thex\tdecode\n");
        long[][] ranges = {
            {0x16A5A, 0x16CA8},
            {0x17434, 0x17478},
            {0x01F70, 0x01FA0},
            {0x021A0, 0x021F8}
        };
        for (long[] range : ranges) dumpRange(listing, range[0], range[1]);

        StringBuilder decompiled = new StringBuilder(
            "STATIC Ghidra output only; no DPP context injected; no runtime or peripheral model.\n");
        DecompInterface decompiler = new DecompInterface();
        if (!decompiler.openProgram(currentProgram)) throw new IllegalStateException(decompiler.getLastMessage());
        try {
            for (int i = 0; i < codeEntries.length; i++) {
                long offset = codeEntries[i];
                decompiled.append(String.format("\n===== ENTRY %06X =====\n", offset));
                Function function = getFunctionAt(toAddr(offset));
                if (function == null) {
                    decompiled.append("NO_FUNCTION\n");
                    continue;
                }
                DecompileResults result = decompiler.decompileFunction(function, 45, monitor);
                if (result.decompileCompleted() && result.getDecompiledFunction() != null) {
                    decompiled.append(result.getDecompiledFunction().getC());
                } else {
                    decompiled.append("DECOMPILE_FAILED ").append(result.getErrorMessage());
                }
                decompiled.append('\n');
            }
        } finally {
            decompiler.dispose();
        }

        String status = "program=" + currentProgram.getName() + "\n"
            + "language=" + currentProgram.getLanguageID() + "\n"
            + "headless_analysis_enabled=" + isHeadlessAnalysisEnabled() + "\n"
            + "read_only_requested=true (launcher flag)\n"
            + "DPP_context=UNKNOWN_NOT_INJECTED\n"
            + "init_entries_17444E_1746A_function_creation=NEVER\n"
            + "function_creation_is_transient_and_project_changes_are_discarded_by_readOnly=true\n";
        Files.writeString(out.resolve("status.txt"), status, StandardCharsets.UTF_8);
        Files.writeString(out.resolve("function_status.tsv"), functionStatus.toString(), StandardCharsets.UTF_8);
        Files.writeString(out.resolve("init_instruction_boundaries.tsv"), boundaryStatus.toString(), StandardCharsets.UTF_8);
        Files.writeString(out.resolve("selected_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        Files.writeString(out.resolve("decompiled_UNVERIFIED.c.txt"), decompiled.toString(), StandardCharsets.UTF_8);
        writeFullImage(out);
        println(status);
        println(functionStatus.toString());
        println(boundaryStatus.toString());
    }
}
