//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;
public class ProbeCaptureStates04112026 extends HeadlessScript {
    private static String hex(byte[] bytes) {
        StringBuilder s=new StringBuilder();for(byte b:bytes)s.append(String.format("%02X",b&255));return s.toString();
    }
    @Override protected void run() throws Exception {
        if (!currentProgram.getName().equals("OK4326.bin") || getScriptArgs().length!=1)
            throw new IllegalArgumentException("Expected OK4326 reference and output directory");
        Path dir=Path.of(getScriptArgs()[0]);Files.createDirectories(dir);
        long[] seeds={0x200,0x208,0x278,0x35C,0x440,0x6D6,0x7E2,0x874,0x980,0x9FC,0xA78,
            0xC4A,0x1705E,0x17D48,0x16E72,0x2CB8,0x356C,0x3580,0x35C4,0x3616,
            0x36BC,0x36D0,0x3714,0x3766,0x1B9A8};
        StringBuilder seedLog=new StringBuilder("offset\twas_instruction\tdisassembled\n");
        for(long p:seeds){Address a=toAddr(p);boolean old=getInstructionAt(a)!=null;
            seedLog.append(String.format("%06X\t%s\t%s%n",p,old,disassemble(a)));}
        long[][] ranges={{0x200,0xC5A},{0x1705E,0x170A0},{0x17D48,0x17D92},{0x16E72,0x16F2A},
            {0x2CB8,0x2D34},{0x356C,0x382E},{0x1B9A8,0x1B9DC}};
        StringBuilder out=new StringBuilder("offset\thex\tdecode\trefs\n");
        for(long[] range:ranges){out.append(String.format("\nRANGE %06X-%06X\n",range[0],range[1]-1));
            for(long p=range[0];p<range[1];){Address a=toAddr(p);Instruction i=getInstructionAt(a);
                if(i==null){out.append(String.format("%06X\t%02X\t.byte\t\n",p,currentProgram.getMemory().getByte(a)&255));p++;}
                else {out.append(String.format("%06X\t%s\t%s\t",p,hex(i.getBytes()),i));
                    for(Reference r:i.getReferencesFrom())out.append(r.getReferenceType()).append('@').append(r.getToAddress()).append(',');
                    out.append('\n');p+=i.getLength();}}}
        Files.writeString(dir.resolve("targeted_listing.tsv"),out.toString(),StandardCharsets.UTF_8);
        Files.writeString(dir.resolve("seed_status.tsv"),seedLog.toString(),StandardCharsets.UTF_8);
        Files.writeString(dir.resolve("status.txt"),"program="+currentProgram.getName()+"\nproject_mode=readOnly\nanalysis_mode=noanalysis; transient explicit seeds\nDPP_context=UNKNOWN_NOT_INJECTED\nBFLDL labels require manual mask/data order; bitoff<80 is RAM.\n",StandardCharsets.UTF_8);
        println(seedLog.toString());
    }
}
