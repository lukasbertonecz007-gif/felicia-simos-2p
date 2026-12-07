//@category C166.Felicia.ReadOnly
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.util.headless.HeadlessScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
public class ProbePulseAux05112026 extends HeadlessScript {
    private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format("%02X",x&255));return s.toString();}
    @Override protected void run() throws Exception {
        if(!currentProgram.getName().equals("OK4326.bin")||getScriptArgs().length!=1)
            throw new IllegalArgumentException("Expected OK4326 and output directory");
        Path d=Path.of(getScriptArgs()[0]);Files.createDirectories(d);
        long[] seeds={0x7C54,0x8E10,0x5F7C,0x2622,0x2BB8,0x2CB8,0x2D48,0x2E1A,0x2E76,
            0x356C,0x3580,0x35C4,0x3616,0x36BC,0x36D0,0x3714,0x3766,
            0x98BC,0x156FC,0x1C01E,0x1C010,0x1C264,0x1C354,0x1C3A8,0x1C3DE,0x1C2B4,
            0x19A2C,0x19A9C,0x19AC0,0x19E00,0x1A676,0xA994,0xAA72,0xAB52,0xABA6,0x8F5C};
        StringBuilder status=new StringBuilder("offset\twas_instruction\tdisassembled\n");
        for(long p:seeds){Address a=toAddr(p);boolean old=getInstructionAt(a)!=null;
            status.append(String.format("%06X\t%s\t%s%n",p,old,disassemble(a)));}
        long[][] ranges={{0x7C54,0x7D14},{0x8E10,0x8E18},{0x5F7C,0x5FA0},{0x2622,0x26CA},
            {0x2BB8,0x2DCC},{0x2E1A,0x2F76},{0x356C,0x380C},
            {0x98BC,0x9A98},{0x156FC,0x15810},{0x1C010,0x1C042},
            {0x1C264,0x1C3A8},{0x1C3A8,0x1C42C},
            {0x19A20,0x19AE8},{0x19E00,0x19E10},{0x1A676,0x1A69A},
            {0xA994,0xAB00},{0xAB52,0xAC0C},{0x8F5C,0x919A}};
        StringBuilder out=new StringBuilder("offset\thex\tdecode\n");
        for(long[] r:ranges){out.append(String.format("\nRANGE %06X-%06X\n",r[0],r[1]-1));
            for(long p=r[0];p<r[1];){Address a=toAddr(p);Instruction i=getInstructionAt(a);
                if(i==null){out.append(String.format("%06X\t%02X\t.byte\n",p,currentProgram.getMemory().getByte(a)&255));p++;}
                else{out.append(String.format("%06X\t%s\t%s\n",p,hex(i.getBytes()),i));p+=i.getLength();}}}
        Files.writeString(d.resolve("targeted_listing.tsv"),out.toString(),StandardCharsets.UTF_8);
        Files.writeString(d.resolve("seed_status.tsv"),status.toString(),StandardCharsets.UTF_8);
        Files.writeString(d.resolve("status.txt"),"program="+currentProgram.getName()+"\nmode=readOnly/noanalysis\nDPP_context=UNKNOWN_NOT_INJECTED\naddress_mapping=normalDPP conditional, not whole-program invariant\n",StandardCharsets.UTF_8);
        println(status.toString());
    }
}
