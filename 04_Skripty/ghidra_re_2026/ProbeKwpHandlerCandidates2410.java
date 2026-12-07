//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class ProbeKwpHandlerCandidates2410 extends HeadlessScript {
    private String hx(byte[] b) {
        StringBuilder s = new StringBuilder();
        for (byte v : b) s.append(String.format("%02X", v & 255));
        return s.toString();
    }
    private void line(StringBuilder out, long addr, String note) {
        Address a = toAddr(addr);
        Instruction i = getInstructionAt(a);
        if (i == null) {
            try { out.append(String.format("%06X\t%s\t.byte\n", addr, hx(new byte[]{currentProgram.getMemory().getByte(a)}))); }
            catch (Exception e) { out.append(String.format("%06X\t<unreadable>\t%s\n", addr, e.getMessage())); }
            return;
        }
        String bytes;
        try { bytes = hx(i.getBytes()); }
        catch (Exception e) { bytes = "<bytes-error>"; }
        out.append(String.format("%06X\t%s\t%s\t%s", addr, bytes, i.toString(), note));
        for (Reference r : i.getReferencesFrom()) out.append("\t").append(r.getReferenceType()).append("@").append(r.getToAddress());
        out.append('\n');
    }
    private void dumpRange(StringBuilder out, long start, long end) {
        long p = start;
        while (p < end) {
            Instruction i = getInstructionAt(toAddr(p));
            if (i == null) { line(out, p++, ""); }
            else { line(out, p, ""); p += i.getLength(); }
        }
    }
    private void dumpRefs(StringBuilder out, long value, String label) {
        Address a = toAddr(value);
        out.append("\n## REFS TO ").append(label).append(" @ ").append(a).append('\n');
        Reference[] refs = getReferencesTo(a);
        for (Reference r : refs) {
            Instruction i = getInstructionAt(r.getFromAddress());
            out.append(r.getFromAddress()).append('\t').append(r.getReferenceType());
            if (i != null) out.append('\t').append(i.toString());
            out.append('\n');
        }
    }
    @Override protected void run() throws Exception {
        if (getScriptArgs().length != 1) throw new IllegalArgumentException("output directory required");
        Path outDir = Path.of(getScriptArgs()[0]); Files.createDirectories(outDir);
        long[] entries = {0x3fea, 0x40b4, 0x1d086, 0x1d094, 0x1d0c0, 0x1d0e2, 0x1d104, 0x1d192, 0x1d228, 0x1d304, 0x1d368, 0x17d48, 0x17fc8};
        StringBuilder status = new StringBuilder();
        status.append("program=").append(currentProgram.getName()).append('\n');
        status.append("read_only_project=true\nno_original_import=true\n");
        status.append("targets ASC0 RX/TX plus reset-call chain 0x17D48->0x17FC8 S0BG init\n");
        StringBuilder functions = new StringBuilder();
        for (long e : entries) {
            Address a = toAddr(e);
            boolean ok = disassemble(a);
            Function f = getFunctionAt(a);
            if (f == null) f = createFunction(a, "PROBE_" + Long.toHexString(e).toUpperCase());
            status.append(String.format("entry=%06X disassembled=%s function=%s\n", e, ok, f == null ? "NONE" : f.getName()));
            functions.append("\n===== ENTRY ").append(String.format("%06X", e)).append(" =====\n");
            if (f != null) {
                DecompInterface d = new DecompInterface();
                if (d.openProgram(currentProgram)) {
                    try {
                        DecompileResults r = d.decompileFunction(f, 20, monitor);
                        if (r.decompileCompleted() && r.getDecompiledFunction() != null) functions.append(r.getDecompiledFunction().getC());
                        else functions.append("DECOMPILE_FAILED ").append(r.getErrorMessage());
                    } finally { d.dispose(); }
                } else functions.append("OPEN_FAILED ").append(d.getLastMessage());
            } else functions.append("NO_FUNCTION\n");
            functions.append('\n');
        }
        StringBuilder listing = new StringBuilder("offset\thex\tdecode\tnote\trefs\n");
        dumpRange(listing, 0x3fc0, 0x4014);
        dumpRange(listing, 0x4088, 0x40e8);
        dumpRange(listing, 0x1d070, 0x1d3b0);
        dumpRange(listing, 0x17d40, 0x17d68);
        dumpRange(listing, 0x17fc0, 0x17fd8);
        for (long[] pair : new long[][]{{0x40b0,0x40d8},{0x1d080,0x1d0d4}}) {
            Address a=toAddr(pair[0]);
            listing.append(String.format("\n## REFERENCES TO REGION %06X-%06X\n",pair[0],pair[1]));
            for(long p=pair[0];p<pair[1];p++) {
                Instruction i=getInstructionAt(toAddr(p));
                if(i!=null && i.getReferencesFrom().length>0) line(listing,p,"");
            }
        }
        dumpRefs(listing,0x17fc8,"S0BG_INIT_TARGET");
        dumpRefs(listing,0xf108,"RP0H_RESET_LATCH");
        dumpRefs(listing,0xff12,"SYSCON");
        dumpRefs(listing,0xfeb4,"S0BG");
        dumpRefs(listing,0xfeb2,"S0RBUF");
        dumpRefs(listing,0xfeb0,"S0TBUF");
        dumpRefs(listing,0xffb0,"S0CON");
        dumpRefs(listing,0xff6e,"S0RIC");
        dumpRefs(listing,0xff6c,"S0TIC");
        dumpRefs(listing,0xe64f,"RX_BUFFER");
        dumpRefs(listing,0xe6af,"RX_INDEX");
        dumpRefs(listing,0xe6b2,"SERIAL_STATUS");
        Files.writeString(outDir.resolve("status.txt"),status.toString(),StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("decompiled_candidates_UNVERIFIED.c.txt"),functions.toString(),StandardCharsets.UTF_8);
        Files.writeString(outDir.resolve("candidate_listing.tsv"),listing.toString(),StandardCharsets.UTF_8);
        println(status.toString());
    }
}