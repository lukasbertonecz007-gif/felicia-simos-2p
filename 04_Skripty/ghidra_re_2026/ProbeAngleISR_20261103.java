// Export a bounded instruction window from the existing read-only OK4326 project.
//@category C166.Felicia
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.TreeMap;
import java.util.Set;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;

public class ProbeAngleISR_20261103 extends HeadlessScript {
    private static String hex(byte[] bytes) {
        StringBuilder out = new StringBuilder();
        for (byte b : bytes) out.append(String.format("%02X", b & 0xff));
        return out.toString();
    }

    @Override
    protected void run() throws Exception {
        if (getScriptArgs().length != 1) {
            throw new IllegalArgumentException("output directory required");
        }
        if (!currentProgram.getName().toLowerCase().contains("ok4326")) {
            throw new IllegalStateException("This probe is restricted to the OK4326 reference project");
        }
        Path output = Path.of(getScriptArgs()[0]);
        Files.createDirectories(output);

        long rangeStart = 0x2600;
        long rangeEnd = 0x2f00;
        long[] baseSeeds = {0x2612, 0x2622, 0x2642, 0x2652, 0x265e,
            0x26a4, 0x26c8, 0x26ca, 0x2e16, 0x2e18, 0x356c};
        Set<Long> seededTargets = new LinkedHashSet<>();
        StringBuilder seedLog = new StringBuilder("address\traw\tdisassemble_result\n");
        for (long value : baseSeeds) {
            Address address = toAddr(value);
            byte first = currentProgram.getMemory().getByte(address);
            boolean decoded = disassemble(address);
            seededTargets.add(value);
            seedLog.append(String.format("%06X\t%02X\t%s%n", value, first & 0xff, decoded));
        }

        // Treat E6 F0/R0 and E6 F3/R3 immediate MOVs as state-pointer candidates,
        // not as function definitions. Decode the source, check its exact 4 bytes,
        // then seed only targets that fall in the bounded IRQ/state region.
        Map<Long, String> stateRows = new TreeMap<>();
        for (int pass = 0; pass < 8; pass++) {
            boolean addedTarget = false;
            for (long source = rangeStart; source + 3 < rangeEnd; source++) {
                Address address = toAddr(source);
                int op = currentProgram.getMemory().getByte(address) & 0xff;
                int reg = currentProgram.getMemory().getByte(address.add(1)) & 0xff;
                if (op != 0xe6 || (reg != 0xf0 && reg != 0xf3)) continue;
                int lo = currentProgram.getMemory().getByte(address.add(2)) & 0xff;
                int hi = currentProgram.getMemory().getByte(address.add(3)) & 0xff;
                long target = lo | ((long) hi << 8);
                boolean decoded = disassemble(address);
                Instruction instruction = getInstructionAt(address);
                byte[] raw = instruction == null ? new byte[0] : instruction.getBytes();
                boolean exact = raw.length == 4 && (raw[0] & 0xff) == op &&
                    (raw[1] & 0xff) == reg && (raw[2] & 0xff) == lo && (raw[3] & 0xff) == hi;
                boolean inScope = target >= rangeStart && target < rangeEnd;
                boolean targetCandidate = exact && inScope;
                if (targetCandidate && !seededTargets.contains(target)) {
                    disassemble(toAddr(target));
                    seededTargets.add(target);
                    addedTarget = true;
                }
                String decode = instruction == null ? ".byte" : instruction.toString();
                stateRows.put(source, String.format(
                    "%06X\tR%d\t%02X%02X%02X%02X\t0x%04X\t%s\t%s\t%s",
                    source, reg == 0xf0 ? 0 : 3, op, reg, lo, hi, target,
                    decoded, exact, targetCandidate) + "\t" + decode + "\n");
            }
            if (!addedTarget) break;
        }
        for (long value : seededTargets) {
            Address address = toAddr(value);
            Instruction instruction = getInstructionAt(address);
            seedLog.append(String.format("%06X\t%02X\t%s%n", value,
                currentProgram.getMemory().getByte(address) & 0xff, instruction != null));
        }
        Files.writeString(output.resolve("seed_status.tsv"), seedLog.toString(), StandardCharsets.UTF_8);
        StringBuilder stateLog = new StringBuilder(
            "source\tregister\traw\timmediate_target\tdisassemble_return\texact_instruction_bytes\ttarget_candidate\tdecode\n");
        for (String row : stateRows.values()) stateLog.append(row);
        Files.writeString(output.resolve("state_targets.tsv"), stateLog.toString(), StandardCharsets.UTF_8);

        StringBuilder listing = new StringBuilder("offset\thex\tdecode\n");
        long[][] listingRanges = {{0x2600, 0x2f00}, {0x3500, 0x36c0}};
        for (long[] range : listingRanges) {
            for (long offset = range[0]; offset < range[1];) {
                Address address = toAddr(offset);
                Instruction instruction = getInstructionAt(address);
                if (instruction == null) {
                    listing.append(String.format("%06X\t%02X\t.byte%n", offset,
                        currentProgram.getMemory().getByte(address) & 0xff));
                    offset++;
                } else {
                    byte[] raw = instruction.getBytes();
                    listing.append(String.format("%06X\t%s\t%s%n", offset, hex(raw), instruction));
                    offset += raw.length;
                }
            }
        }
        Files.writeString(output.resolve("selected_listing.tsv"), listing.toString(), StandardCharsets.UTF_8);
        Files.writeString(output.resolve("status.txt"),
            "program=" + currentProgram.getName() + "\nread_only_project=true\n" +
            "analysis_context=UNKNOWN; CP/interrupt semantics interpreted from raw instructions\n",
            StandardCharsets.UTF_8);
    }
}
