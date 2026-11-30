// Create functions Ghidra's auto-analysis missed because they are only reached through vtables: scan the
// non-executable initialized blocks for runs of >= 3 consecutive pointers into executable memory (vtables) and
// disassemble + create a function at every target that isn't inside one yet. Then re-run ExportDecomp.
// @category C47
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.mem.MemoryBlock;

public class CreateVtableFunctions extends GhidraScript {
    @Override
    public void run() throws Exception {
        int created = 0, runs = 0;
        for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
            if (b.isExecute() || !b.isInitialized()) continue;
            Address a = b.getStart();
            java.util.List<Address> run = new java.util.ArrayList<>();
            while (a.add(4).compareTo(b.getEnd()) <= 0 && !monitor.isCancelled()) {
                long v = getInt(a) & 0xffffffffL;
                Address t = toAddr(v);
                MemoryBlock tb = currentProgram.getMemory().getBlock(t);
                if (tb != null && tb.isExecute()) { run.add(t); }
                else {
                    if (run.size() >= 3) { runs++; created += make(run); }
                    run.clear();
                }
                a = a.add(4);
            }
            if (run.size() >= 3) { runs++; created += make(run); }
        }
        println("CreateVtableFunctions: " + runs + " pointer runs, " + created + " functions created");
    }

    private int make(java.util.List<Address> targets) {
        int n = 0;
        for (Address t : targets) {
            if (getFunctionContaining(t) != null) continue;
            if (getInstructionAt(t) == null) new DisassembleCommand(new AddressSet(t), null, true).applyTo(currentProgram, monitor);
            if (getInstructionAt(t) == null) continue;
            if (new CreateFunctionCmd(t).applyTo(currentProgram, monitor)) n++;
        }
        return n;
    }
}
