// Export every function's decompiled C of the current program to <outdir>/<program>.c (outdir = first script arg),
// one block per function headed by "// ==== <address> <name>" so the file can be grepped by address or name.
// @category C47
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import java.io.File;
import java.io.PrintWriter;

public class ExportDecomp extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        File outDir = new File(args.length > 0 ? args[0] : "J:/Tools/ghidra_projects/decomp");
        outDir.mkdirs();
        File out = new File(outDir, currentProgram.getName() + ".c");
        DecompInterface d = new DecompInterface();
        d.openProgram(currentProgram);
        int n = 0, failed = 0;
        try (PrintWriter w = new PrintWriter(out, "UTF-8")) {
            FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
            while (it.hasNext() && !monitor.isCancelled()) {
                Function f = it.next();
                w.println("// ==== " + f.getEntryPoint() + " " + f.getName());
                DecompileResults r = d.decompileFunction(f, 60, monitor);
                if (r != null && r.decompileCompleted()) w.println(r.getDecompiledFunction().getC());
                else { w.println("// (decompile failed)"); failed++; }
                n++;
            }
        }
        d.dispose();
        println("ExportDecomp: " + n + " functions (" + failed + " failed) -> " + out);
    }
}
