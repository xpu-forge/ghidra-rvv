# M3 — RVV 1.0 segment / strided / indexed memory + fault-only-first +
# whole-register + mask load/store.
#
# Spec: RVV 1.0 §7.4 / §7.5 / §7.6 / §7.7 / §7.8 / §7.9 / §7.10 / §7.11.
# Constructors in data/languages/rvv_memory.sinc.
# Build:
#   riscv64-unknown-elf-as -march=rv64gcv -mabi=lp64d m3_memory.s -o m3_memory.o

    .text
    .globl  _rvv_m3_memory
    .type   _rvv_m3_memory, @function
_rvv_m3_memory:
    vsetvli   a0, a1, e32, m1, ta, ma

    # Unit-stride loads / stores per-EEW.
    vle8.v    v8,  (a0)
    vle16.v   v8,  (a0)
    vle32.v   v8,  (a0)
    vle64.v   v8,  (a0)
    vse8.v    v8,  (a0)
    vse16.v   v8,  (a0)
    vse32.v   v8,  (a0)
    vse64.v   v8,  (a0)

    # Mask load / store.
    vlm.v     v8,  (a0)
    vsm.v     v8,  (a0)

    # Fault-only-first.
    vle8ff.v  v8,  (a0)
    vle16ff.v v8,  (a0)
    vle32ff.v v8,  (a0)
    vle64ff.v v8,  (a0)

    # Whole-register load / store (no vtype dependence).
    vl1re8.v  v8,  (a0)
    vl1re16.v v8,  (a0)
    vl1re32.v v8,  (a0)
    vl1re64.v v8,  (a0)
    vl2re32.v v8,  (a0)
    vl4re32.v v8,  (a0)
    vl8re32.v v8,  (a0)
    vs1r.v    v8,  (a0)
    vs2r.v    v8,  (a0)
    vs4r.v    v8,  (a0)
    vs8r.v    v8,  (a0)

    # Strided loads / stores per-EEW.
    vlse8.v   v8,  (a0), a2
    vlse16.v  v8,  (a0), a2
    vlse32.v  v8,  (a0), a2
    vlse64.v  v8,  (a0), a2
    vsse8.v   v8,  (a0), a2
    vsse16.v  v8,  (a0), a2
    vsse32.v  v8,  (a0), a2
    vsse64.v  v8,  (a0), a2

    # Indexed loads / stores per-EEW (vluxei / vloxei / vsuxei / vsoxei).
    vluxei8.v   v8,  (a0), v12
    vluxei16.v  v8,  (a0), v12
    vluxei32.v  v8,  (a0), v12
    vluxei64.v  v8,  (a0), v12
    vloxei8.v   v8,  (a0), v12
    vloxei16.v  v8,  (a0), v12
    vloxei32.v  v8,  (a0), v12
    vloxei64.v  v8,  (a0), v12
    vsuxei8.v   v8,  (a0), v12
    vsuxei16.v  v8,  (a0), v12
    vsuxei32.v  v8,  (a0), v12
    vsuxei64.v  v8,  (a0), v12
    vsoxei8.v   v8,  (a0), v12
    vsoxei16.v  v8,  (a0), v12
    vsoxei32.v  v8,  (a0), v12
    vsoxei64.v  v8,  (a0), v12

    # Segment unit-stride (sample nf=2,4,8 across EEWs to keep file small).
    vlseg2e8.v   v8,  (a0)
    vlseg2e16.v  v8,  (a0)
    vlseg2e32.v  v8,  (a0)
    vlseg2e64.v  v8,  (a0)
    vlseg4e32.v  v8,  (a0)
    vlseg8e32.v  v8,  (a0)
    vsseg2e32.v  v8,  (a0)
    vsseg4e32.v  v8,  (a0)
    vsseg8e32.v  v8,  (a0)

    # Segment strided.
    vlsseg2e32.v v8,  (a0), a2
    vlsseg4e32.v v8,  (a0), a2
    vssseg2e32.v v8,  (a0), a2
    vssseg4e32.v v8,  (a0), a2

    # Segment indexed.
    vluxseg2ei32.v v8, (a0), v12
    vloxseg2ei32.v v8, (a0), v12
    vsuxseg2ei32.v v8, (a0), v12
    vsoxseg2ei32.v v8, (a0), v12

    ret
    .size   _rvv_m3_memory, .-_rvv_m3_memory
