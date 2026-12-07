//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeUnitsAndLimiter04112026 extends HeadlessScript {
    private static String hex(byte[] bytes) {
        StringBuilder s = new StringBuilder();
        for (byte b : bytes) s.append(String.format("%02X", b & 255));
        return s.toString();
    }
    @Override protected void run() throws Exception {
        if (!currentProgram.getName().equals("OK4326.bin") || getScriptArgs().length != 1)
            throw new IllegalArgumentException("OK4326 reference and one output directory required");
        Path dir = Path.of(getScriptArgs()[0]);
        Files.createDirectories(dir);
        long[] seeds = {0xAEBA, 0xAEE6, 0xB0AA, 0xB0CA, 0xB1E0,
            0x1C01E, 0x1C0CA, 0x1C0DE, 0x1C11A, 0x6092, 0x6544, 0xB92C, 0xBDF4};
        StringBuilder seedLog = new StringBuilder("offset\twas_instruction\tdisassembled\n");
        for (long p : seeds) {
            Address a = toAddr(p);
            boolean old = getInstructionAt(a) != null;
            seedLog.append(String.format("%06X\t%s\t%s%n", p, old, disassemble(a)));
        }
        long[][] ranges = {{0xAEBA,0xB008},{0xB0AA,0xB240},
            {0x1C01E,0x1C04E},{0x1C0BC,0x1C11A},{0x1C11A,0x1C146},{0x6080,0x60C0},
            {0x6544,0x65E0},{0xB92C,0xB9A0},{0xBDF4,0xBEEC}};
        StringBuilder out = new StringBuilder("offset\thex\tdecode\trefs\n");
        for (long[] range : ranges) {
            out.append(String.format("\nRANGE %06X-%06X\n", range[0],range[1]-1));
            for (long p=range[0];p<range[1];) {
                Address a=toAddr(p);
                Instruction i=getInstructionAt(a);
                if (i==null) {
                    out.append(String.format("%06X\t%02X\t.byte\t\n",p,currentProgram.getMemory().getByte(a)&255));
                    p++;
                } else {
                    out.append(String.format("%06X\t%s\t%s\t",p,hex(i.getBytes()),i));
                    for (Reference r:i.getReferencesFrom()) out.append(r.getReferenceType()).append('@').append(r.getToAddress()).append(',');
                    out.append('\n');p+=i.getLength();
                }
            }
        }
        Files.writeString(dir.resolve("targeted_listing.tsv"),out.toString(),StandardCharsets.UTF_8);
        Files.writeString(dir.resolve("seed_status.tsv"),seedLog.toString(),StandardCharsets.UTF_8);
        Files.writeString(dir.resolve("status.txt"),"program="+currentProgram.getName()+"\nproject_mode=readOnly\nanalysis_mode=noanalysis; explicit transient seeds only\nDPP_context=UNKNOWN_NOT_INJECTED\n",StandardCharsets.UTF_8);
        println(seedLog.toString());
    }
}
