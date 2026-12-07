// Targeted static evidence from an existing read-only analysis project.
//@category C166.Felicia
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;

public class ProbeSimosConsumers extends HeadlessScript {
    private String hx(byte[] b) {
        StringBuilder s=new StringBuilder();
        for(byte v:b)s.append(String.format("%02X",v&255));
        return s.toString();
    }
    @Override protected void run() throws Exception {
        if(getScriptArgs().length!=1)throw new IllegalArgumentException("output directory required");
        Path out=Path.of(getScriptArgs()[0]); Files.createDirectories(out);
        long[] entries={0x4110,0x4354,0x4442,0x482c,0x8390,0x8836,0xb7bc,0xb996,0x15160,
            0x1bf46,0x1bf6a,0x1c0ca,0x1c0de,0x1c106,0x1c11a,0x1c132,0x1c148,0x1c160};
        StringBuilder seeds=new StringBuilder("entry\tfunction_created_or_found\n");
        for(long entry:entries) {
            Address a=toAddr(entry); disassemble(a);
            Function f=getFunctionAt(a);
            if(f==null)f=createFunction(a,null);
            seeds.append(String.format("%06X\t%s\n",entry,f==null?"NO_FUNCTION":f.getName()));
        }
        Files.writeString(out.resolve("seed_status.tsv"),seeds.toString(),StandardCharsets.UTF_8);
        StringBuilder listing=new StringBuilder("offset\thex\tdecode\n");
        long[][] ranges={{0x4100,0x5000},{0x8300,0x8d00},{0xb700,0xba00},{0x15160,0x15340},{0x18600,0x18700},{0x1bf00,0x1c270}};
        for(long[] range:ranges) {
            for(long p=range[0];p<range[1];) {
                Address a=toAddr(p); Instruction ins=getInstructionAt(a);
                byte[] raw; String text;
                if(ins==null){raw=new byte[]{currentProgram.getMemory().getByte(a)};text=".byte";}
                else {raw=ins.getBytes();text=ins.toString();}
                listing.append(String.format("%06X\t%s\t%s\n",p,hx(raw),text)); p+=raw.length;
            }
        }
        Files.writeString(out.resolve("selected_listing.tsv"),listing.toString(),StandardCharsets.UTF_8);
        DecompInterface d=new DecompInterface();
        StringBuilder c=new StringBuilder("STATIC TOOL OUTPUT ONLY. DPP context remains unknown. No peripheral or engine model.\n");
        if(!d.openProgram(currentProgram))throw new IllegalStateException(d.getLastMessage());
        try {
            for(long entry:entries) {
                c.append(String.format("\n===== %06X =====\n",entry));
                Function f=getFunctionAt(toAddr(entry));
                if(f==null){c.append("NO_FUNCTION\n");continue;}
                DecompileResults r=d.decompileFunction(f,30,monitor);
                if(r.decompileCompleted()&&r.getDecompiledFunction()!=null)c.append(r.getDecompiledFunction().getC());
                else c.append("FAILED ").append(r.getErrorMessage());
                c.append('\n');
            }
        }finally{d.dispose();}
        Files.writeString(out.resolve("decompiled_UNVERIFIED.c.txt"),c.toString(),StandardCharsets.UTF_8);
        Files.writeString(out.resolve("status.txt"),"program="+currentProgram.getName()+"\nDPP_context=UNKNOWN\nread_only_project=true\n",StandardCharsets.UTF_8);
    }
}
