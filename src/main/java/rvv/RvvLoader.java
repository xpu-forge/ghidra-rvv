package rvv;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

import ghidra.app.util.bin.ByteProvider;
import ghidra.app.util.opinion.LoadSpec;
import ghidra.app.util.opinion.RawBinaryLoader;

/**
 * Placeholder loader for RISC-V Vector / matrix-extension binaries.
 *
 * RVV code does not have its own container format — it lives inside
 * regular RV64GC ELF files (EM_RISCV = 243), with the V extension
 * enabled via the {@code .riscv.attributes} section. For production
 * use the mainline RISC-V ELF loader is the right entry point and
 * this module's {@code RVV:LE:64:*} languages are selected via the
 * language picker after import.
 *
 * This loader exists so the extension registers a discoverable name
 * for users importing raw firmware blobs that contain RVV code with
 * no ELF wrapper (e.g., bare-metal accelerator microcode dumps).
 */
public class RvvLoader extends RawBinaryLoader {

    @Override
    public String getName() {
        return "RISC-V Vector (raw)";
    }

    @Override
    public Collection<LoadSpec> findSupportedLoadSpecs(ByteProvider provider) {
        List<LoadSpec> specs = new ArrayList<>();
        return specs;
    }
}
