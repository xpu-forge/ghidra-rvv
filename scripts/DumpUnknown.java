// Collect unknown / unrecognized opcodes from RISC-V Vector disassembly and
// dump them to /tmp/ghidra_unknown_rvv.txt for analysis. RVV instructions
// are 32 bits (4 bytes).
//
// @category Rvv
// @keybinding
// @menupath Analysis.RVV.Dump Unknown

import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.Memory;
import java.io.*;

public class DumpUnknown extends GhidraScript {

    @Override
    protected void run() throws Exception {
        String outPath = "/tmp/ghidra_unknown_rvv.txt";
        PrintWriter pw = new PrintWriter(new FileWriter(outPath));
        Memory memory = currentProgram.getMemory();
        InstructionIterator iter = currentProgram.getListing().getInstructions(true);

        int total = 0, unknown = 0;
        java.util.Map<String, Integer> opcodes = new java.util.TreeMap<>();

        pw.println("Program: " + currentProgram.getName());
        pw.println("Language: " + currentProgram.getLanguageID());
        pw.println("");

        while (iter.hasNext()) {
            if (monitor.isCancelled()) break;

            Instruction instr = iter.next();
            total++;
            String mnemonic = instr.getMnemonicString();

            if ("UNKNOWN".equals(mnemonic) || "??".equals(mnemonic) ||
                (mnemonic != null && mnemonic.startsWith("UNKNOWN"))) {
                unknown++;
                try {
                    int instrLen = instr.getLength();
                    int readLen = Math.min(instrLen > 0 ? instrLen : 4, 8);
                    byte[] bytes = new byte[readLen];
                    memory.getBytes(instr.getAddress(), bytes);

                    StringBuilder keyBuilder = new StringBuilder();
                    for (int i = 0; i < readLen; i++) {
                        keyBuilder.append(String.format("%02X", bytes[i] & 0xFF));
                    }
                    String key = keyBuilder.toString();
                    opcodes.merge(key, 1, Integer::sum);

                    pw.println("  " + instr.getAddress() + ": " + key);
                } catch (Exception e) {
                    pw.println("  " + instr.getAddress() + ": (read error)");
                }
            }
        }

        pw.println("");
        pw.println("Total: " + total + " instructions, " + unknown + " UNKNOWN");
        pw.println("");
        pw.println("UNKNOWN opcode patterns:");
        for (var entry : opcodes.entrySet()) {
            pw.println("  " + entry.getValue() + "x " + entry.getKey());
        }

        pw.close();
        println("Unknown analysis written to " + outPath);
        println("Total: " + total + " instructions, " + unknown + " UNKNOWN");
    }
}
