//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;
public class ProbeFuelFactor04112026 extends HeadlessScript {
    private static String hex(byte[] bytes) {
        StringBuilder s=new StringBuilder();for(byte b:bytes)s.append(String.format("%02X",b&255));return s.toString();
    }
    @Override protected void run() throws Exception {
        if (!currentProgram.getName().equals("OK4326.bin") || getScriptArgs().length!=1)
            throw new IllegalArgumentException("Expected OK4326 reference and output directory");
        Path dir=Path.of(getScriptArgs()[0]);Files.createDirectories(dir);
        long[] seeds={0x4110,0x4354,0x4442,0x482C,0x4B88,0x4C78,0x4CDE,0x1C080,
            0x15000,0x15160,0x179C0,0x17FEC,0x440A,0x96F8,0x722A,
            0xCA72,0xCAB8,0xCBFC,0x8DE0,0x17570,0x177EA,0x3A40,0x17436,0x1744E,0x96F4,0x1766A};
        StringBuilder seedsOut=new StringBuilder("offset\twas_instruction\tdisassembled\n");
        for(long p:seeds){Address a=toAddr(p);boolean old=getInstructionAt(a)!=null;
            seedsOut.append(String.format("%06X\t%s\t%s%n",p,old,disassemble(a)));}
        long[][] ranges={{0x4110,0x42D4},{0x4354,0x4700},{0x482C,0x4D98},{0x1C080,0x1C096},
            {0x15000,0x1521A},{0x179C0,0x17A98},{0x17FEC,0x17FF2},
            {0x96F8,0x9748},{0x722A,0x7344},{0x17570,0x17594},{0x8DE0,0x8E10},
            {0x1BB60,0x1BB80},{0x1BC20,0x1BC40},{0x1BCF0,0x1BD00},
            {0xCA72,0xCC0C},{0x8EF0,0x8F12},{0x177EA,0x17930},
            {0x3A40,0x3AB6},{0x17436,0x17474},{0x96F4,0x96F8},{0x1766A,0x17686}};
        StringBuilder out=new StringBuilder("offset\thex\tdecode\trefs\n");
        for(long[] range:ranges){out.append(String.format("\nRANGE %06X-%06X\n",range[0],range[1]-1));
            for(long p=range[0];p<range[1];){Address a=toAddr(p);Instruction i=getInstructionAt(a);
                if(i==null){out.append(String.format("%06X\t%02X\t.byte\t\n",p,currentProgram.getMemory().getByte(a)&255));p++;}
                else {out.append(String.format("%06X\t%s\t%s\t",p,hex(i.getBytes()),i));
                    for(Reference r:i.getReferencesFrom())out.append(r.getReferenceType()).append('@').append(r.getToAddress()).append(',');
                    out.append('\n');p+=i.getLength();}}}
        out.append("\nDIRECT REFERENCES\n");
        for(long target:new long[]{0xE0EC,0xE0FE,0xF6E8,0xFD16,0xCAB8,0xCBFC,0x4442,0x482C}){
            out.append(String.format("TARGET %06X\n",target));
            for(Reference r:getReferencesTo(toAddr(target))) {
                Instruction i=getInstructionAt(r.getFromAddress());
                out.append(r.getFromAddress()).append('\t').append(r.getReferenceType()).append('\t')
                    .append(i==null?".byte/unknown":i.toString()).append('\n');}}
        Files.writeString(dir.resolve("targeted_listing.tsv"),out.toString(),StandardCharsets.UTF_8);
        Files.writeString(dir.resolve("seed_status.tsv"),seedsOut.toString(),StandardCharsets.UTF_8);
        Files.writeString(dir.resolve("status.txt"),"program="+currentProgram.getName()+"\nproject_mode=readOnly\nanalysis_mode=noanalysis; explicit transient seeds\nDPP_context=UNKNOWN_NOT_INJECTED\nROM operands must distinguish memory and immediate. Bitoff<80 is RAM.\n",StandardCharsets.UTF_8);
        println(seedsOut.toString());
    }
}
