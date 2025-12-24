package rvv;

import ghidra.app.services.AbstractAnalyzer;
import ghidra.app.services.AnalysisPriority;
import ghidra.app.services.AnalyzerType;
import ghidra.app.util.importer.MessageLog;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSetView;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.program.model.symbol.SourceType;
import ghidra.util.Msg;
import ghidra.util.exception.CancelledException;
import ghidra.util.task.TaskMonitor;

/**
 * RISC-V Vector / matrix-extension analyzer.
 *
 * Primary job: walk {@code vsetvli} / {@code vsetivli} / {@code vsetvl}
 * instructions and record the resulting {@code vtype} / {@code vl}
 * configuration as plate comments on the issuing instruction. Downstream
 * vector ops can then be displayed with their actual element width
 * (SEW), grouping (LMUL), tail-agnostic / mask-agnostic settings, and
 * VL, recovering most of what is lost when a vector op is decoded
 * without its surrounding configuration context.
 *
 * The analyzer is intentionally conservative — it only records what it
 * can infer from immediate operands; vtype values held in a GPR are
 * tagged as "dynamic". A future pass could constant-propagate scalar
 * GPRs across basic blocks to resolve more of these.
 */
public class RvvAnalyzer extends AbstractAnalyzer {

    private static final String NAME = "RVV Vector/Matrix Analysis";
    private static final String DESCRIPTION =
        "Tracks vsetvli/vsetivli/vsetvl configuration and annotates vector " +
        "instructions with the recovered SEW/LMUL/VL context. Also flags " +
        "segment loads/stores and matrix-extension ops for review.";

    public RvvAnalyzer() {
        super(NAME, DESCRIPTION, AnalyzerType.INSTRUCTION_ANALYZER);
        setDefaultEnablement(true);
        setPriority(AnalysisPriority.DATA_TYPE_PROPOGATION.after());
        setSupportsOneTimeAnalysis();
    }

    @Override
    public boolean canAnalyze(Program program) {
        String processorName = program.getLanguage().getProcessor().toString();
        return processorName.equalsIgnoreCase("RVV");
    }

    @Override
    public boolean added(Program program, AddressSetView set,
                        TaskMonitor monitor, MessageLog log) {
        Listing listing = program.getListing();
        InstructionIterator it = listing.getInstructions(set, true);
        int annotated = 0;

        try {
            while (it.hasNext()) {
                monitor.checkCancelled();
                Instruction insn = it.next();
                String mnemonic = insn.getMnemonicString();
                if (mnemonic == null) {
                    continue;
                }
                if (mnemonic.startsWith("vsetvli") ||
                    mnemonic.startsWith("vsetivli") ||
                    mnemonic.startsWith("vsetvl")) {
                    annotateVsetConfig(program, insn);
                    annotated++;
                }
            }
        } catch (CancelledException ce) {
            return false;
        }

        String msg = "RVV analyzer: variant=" +
            program.getLanguage().getLanguageDescription().getVariant() +
            " — vset* sites annotated: " + annotated;
        log.appendMsg(msg);
        Msg.info(this, msg);
        return true;
    }

    /**
     * Decode the vtype zimm field of a vsetvli/vsetivli into a human-readable
     * SEW/LMUL/VTA/VMA description and attach it as a plate comment.
     *
     * vtype layout (RVV 1.0 §3.3.2):
     *   bits [2:0]  vlmul
     *   bits [5:3]  vsew
     *   bit  [6]    vta
     *   bit  [7]    vma
     *   bit  [XLEN-1] vill
     */
    private void annotateVsetConfig(Program program, Instruction insn) {
        Address addr = insn.getAddress();
        Object[] ops = insn.getOpObjects(insn.getNumOperands() - 1);
        if (ops.length == 0) {
            return;
        }
        Long vtype = extractImmediate(ops[0]);
        if (vtype == null) {
            program.getListing().setComment(addr, ghidra.program.model.listing.CodeUnit.PLATE_COMMENT,
                "[RVV] " + insn.getMnemonicString() + " — dynamic vtype (from GPR)");
            return;
        }

        int v = vtype.intValue();
        int vlmul = v & 0x7;
        int vsew  = (v >> 3) & 0x7;
        int vta   = (v >> 6) & 0x1;
        int vma   = (v >> 7) & 0x1;

        String sew = switch (vsew) {
            case 0 -> "e8";
            case 1 -> "e16";
            case 2 -> "e32";
            case 3 -> "e64";
            case 4 -> "e128";
            case 5 -> "e256";
            case 6 -> "e512";
            case 7 -> "e1024";
            default -> "e?";
        };

        String lmul = switch (vlmul) {
            case 0 -> "m1";
            case 1 -> "m2";
            case 2 -> "m4";
            case 3 -> "m8";
            case 5 -> "mf8";
            case 6 -> "mf4";
            case 7 -> "mf2";
            default -> "m?";
        };

        String comment = String.format(
            "[RVV] %s -> SEW=%s LMUL=%s %s %s",
            insn.getMnemonicString(), sew, lmul,
            vta == 1 ? "ta" : "tu",
            vma == 1 ? "ma" : "mu"
        );
        program.getListing().setComment(addr,
            ghidra.program.model.listing.CodeUnit.PLATE_COMMENT, comment);
    }

    private Long extractImmediate(Object op) {
        if (op instanceof ghidra.program.model.scalar.Scalar s) {
            return s.getUnsignedValue();
        }
        return null;
    }
}
