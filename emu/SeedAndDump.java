// SPDX-License-Identifier: GPL-2.0-only
// Headless: seed entry points (args: seg:off ...), analyze, dump listing + decompiled C.
// Output: <projectdir>/../out/<program>.c and .lst
import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import java.io.*;

public class SeedAndDump extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        AddressFactory af = currentProgram.getAddressFactory();
        for (String a : args) {
            Address ad = af.getAddress(a);
            if (ad == null) { println("bad addr " + a); continue; }
            new DisassembleCommand(ad, null, true).applyTo(currentProgram, monitor);
            new CreateFunctionCmd(ad).applyTo(currentProgram, monitor);
        }
        analyzeAll(currentProgram);
        String name = currentProgram.getName().replace(".bin", "");
        File outdir = new File("ghidra-out");
        outdir.mkdirs();
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        try (PrintWriter c = new PrintWriter(new File(outdir, name + ".c"));
             PrintWriter l = new PrintWriter(new File(outdir, name + ".lst"))) {
            int nf = 0;
            for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
                nf++;
                DecompileResults r = di.decompileFunction(f, 60, monitor);
                c.println("// ==== " + f.getName() + " @ " + f.getEntryPoint());
                if (r != null && r.decompileCompleted()) c.println(r.getDecompiledFunction().getC());
                else c.println("// decompile failed");
            }
            for (Instruction ins : currentProgram.getListing().getInstructions(true)) {
                Function f = getFunctionContaining(ins.getAddress());
                l.println(ins.getAddress() + "  " + ins + (f != null && f.getEntryPoint().equals(ins.getAddress()) ? "    ; <<< " + f.getName() : ""));
            }
            println("functions: " + nf);
        }
    }
}
