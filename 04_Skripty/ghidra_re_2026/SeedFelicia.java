// Seed only instruction boundaries independently checked in the binary.
// No physical map names, DPP assumptions, or ECU peripheral model are injected.
//@category C166.Felicia
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;

public class SeedFelicia extends HeadlessScript {
    @Override
    protected void run() throws Exception {
        long[] functions = {0x4110, 0x17a98, 0x1c106, 0x1c264, 0x1c2b4, 0x1c302, 0x1c354,
            0x1c3a8, 0x1c3c4, 0x1c3de, 0x1c42c, 0x1c476, 0x1c498};
        for (long value : functions) {
            Address a = toAddr(value);
            if (value == 0x4110 && ((currentProgram.getMemory().getByte(a) & 255) != 0x88
                    || (currentProgram.getMemory().getByte(a.add(1)) & 255) != 0x60)) {
                println("SKIP 004110: reference function prologue absent in this image (FF block).");
                continue;
            }
            boolean decoded = disassemble(a);
            if (getFunctionAt(a) == null) createFunction(a, null);
            println("SEED " + a + " decoded=" + decoded);
        }
        long[] boundaries = {0, 0x41a6, 0x41b6, 0x41d0,
            0x86fa, 0x9408, 0x9730, 0x9f64, 0xa1a0,
            0xaefc, 0xafb6};
        for (long value : boundaries) disassemble(toAddr(value));
        println("DPP context intentionally left UNKNOWN. Boot DPP writes are evidence,");
        println("not proof that values remain constant throughout all control paths.");
    }
}
