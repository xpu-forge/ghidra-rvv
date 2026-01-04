// RISC-V Vector Master Analysis Script.
// Runs all RVV analysis scripts in sequence for comprehensive vector
// kernel analysis. Designed to mirror the AnalyzeGPU orchestrator pattern
// from the sibling ghidra-* repositories.
//
// Usage: Run from Ghidra Script Manager or via headless -postScript after
// importing an ELF / raw binary containing RVV code under one of the
// RVV:LE:64:* language IDs.
//
// @category Rvv
// @keybinding
// @menupath Analysis.RVV.Analyze All

import ghidra.app.script.GhidraScript;

public class AnalyzeRvv extends GhidraScript {

    @Override
    protected void run() throws Exception {
        println("=== RISC-V Vector Comprehensive Analysis ===");
        println("Program:  " + currentProgram.getName());
        println("Language: " + currentProgram.getLanguageID());
        println("Variant:  " +
            currentProgram.getLanguage().getLanguageDescription().getVariant());
        println("");

        // 1. Force-disassemble executable blocks. RVV code may be reached
        //    only by indirect branches that the linear pass misses.
        println("--- Phase 1: Force Disassembly ---");
        runScript("DisassembleAll");

        // 2. The built-in RvvAnalyzer registers itself on the program and
        //    walks every vsetvli / vsetivli / vsetvl site to annotate the
        //    resolved SEW / LMUL / VTA / VMA. We trigger a one-time
        //    analysis pass to make sure it has run.
        println("");
        println("--- Phase 2: vsetvl* configuration tracking ---");
        analyzeAll(currentProgram);

        // 3. Dump anything still UNKNOWN for follow-up.
        println("");
        println("--- Phase 3: Unknown-opcode coverage report ---");
        runScript("DumpUnknown");

        println("");
        println("=== RVV Analysis Complete ===");
    }
}
