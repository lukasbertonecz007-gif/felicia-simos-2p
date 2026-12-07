//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;
public class ProbeThrottle05112026 extends HeadlessScript {
    private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format("%02X",x&255));return s.toString();}
    @Override protected void run() throws Exception {
        if(!currentProgram.getName().equals("OK4326.bin")||getScriptArgs().length!=1)
            throw new IllegalArgumentException("Expected OK4326 reference and output directory");
        Path d=Path.of(getScriptArgs()[0]);Files.createDirectories(d);
        long[] seeds={0x90F0,0x937A,0x9E4E,0x9B4E,0xD102,0x5B18,0x5BA6,0x5930,0x17DFA,
            0x19CBE,0x1C042,0x1BEEC,0x1BF46,0x1BF6A,0x1C0BC,0x1C1B4,0x1C2B4,0x1C3C4,
            0x99B0,0x96F4,0x722A,0x17474,0x9E0C};
        StringBuilder seedOut=new StringBuilder("offset\twas_instruction\tdisassembled\n");
        for(long p:seeds){Address a=toAddr(p);boolean old=getInstructionAt(a)!=null;
            seedOut.append(String.format("%06X\t%s\t%s%n",p,old,disassemble(a)));}
        long[][] ranges={{0x90F0,0x965A},{0x9B4E,0x9EB0},{0xD102,0xD356},
            {0x5B18,0x5BD2},{0x5930,0x5978},{0x17DFA,0x17E66},{0x19CBE,0x19D06},
            {0x1C042,0x1C080},{0x1BEEC,0x1BF7A},{0x1C0BC,0x1C0CA},
            {0x1C1B4,0x1C1D0},{0x1C2B4,0x1C302},{0x1C3C4,0x1C3DE},
            {0x99B0,0x99E0},{0x96F4,0x981E},{0x722A,0x7348},{0x17474,0x174AE}};
        StringBuilder out=new StringBuilder("offset\thex\tdecode\trefs\n");
        for(long[] r:ranges){out.append(String.format("\nRANGE %06X-%06X\n",r[0],r[1]-1));
            for(long p=r[0];p<r[1];){Address a=toAddr(p);Instruction i=getInstructionAt(a);
                if(i==null){out.append(String.format("%06X\t%02X\t.byte\t\n",p,currentProgram.getMemory().getByte(a)&255));p++;}
                else{out.append(String.format("%06X\t%s\t%s\t",p,hex(i.getBytes()),i));
                    for(Reference ref:i.getReferencesFrom())out.append(ref.getReferenceType()).append('@').append(ref.getToAddress()).append(',');
                    out.append('\n');p+=i.getLength();}}}
        out.append("\nDIRECT REFERENCES (navigation only; raw operand scan can expose missing xrefs)\n");
        for(long p:new long[]{0xE09A,0xE09C,0xE094,0xE098,0xE028,0xE024,0xE022,0xE04C,0xE044,0xFD30}){
            out.append(String.format("TARGET %06X\n",p));
            for(Reference r:getReferencesTo(toAddr(p))){Instruction i=getInstructionAt(r.getFromAddress());
                out.append(r.getFromAddress()).append('\t').append(r.getReferenceType()).append('\t').append(i==null?".byte/unknown":i.toString()).append('\n');}}
        Files.writeString(d.resolve("targeted_listing.tsv"),out.toString(),StandardCharsets.UTF_8);
        Files.writeString(d.resolve("seed_status.tsv"),seedOut.toString(),StandardCharsets.UTF_8);
        Files.writeString(d.resolve("status.txt"),"program="+currentProgram.getName()+"\nmode=readOnly/noanalysis\nDPP_context=UNKNOWN_NOT_INJECTED; normal mapping applied conditionally in reports\nEXT/BFLDL and low-bitoff labels require recorded ISA errata\n",StandardCharsets.UTF_8);
        println(seedOut.toString());
    }
}
