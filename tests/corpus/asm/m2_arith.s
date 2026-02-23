# M2 — RVV 1.0 vector arithmetic (integer + float + FMA).
#
# Spec: RVV 1.0 §11 (integer), §13 (float). Constructors live in
# data/languages/rvv_alu.sinc and data/languages/rvv_float.sinc.
# Build:
#   riscv64-unknown-elf-as -march=rv64gcv -mabi=lp64d m2_arith.s -o m2_arith.o

    .text
    .globl  _rvv_m2_arith
    .type   _rvv_m2_arith, @function
_rvv_m2_arith:
    # Configure SEW=32, LMUL=m1 so float ops are well-typed.
    vsetvli   a0, a1, e32, m1, ta, ma

    # Integer add/sub family — vv / vx / vi shapes.
    vadd.vv   v8, v12, v16
    vadd.vx   v8, v12, a2
    vadd.vi   v8, v12, 5
    vsub.vv   v8, v12, v16
    vsub.vx   v8, v12, a2
    vrsub.vx  v8, v12, a2
    vrsub.vi  v8, v12, 7

    # Min/max + bitwise.
    vminu.vv  v8, v12, v16
    vmin.vv   v8, v12, v16
    vmaxu.vv  v8, v12, v16
    vmax.vv   v8, v12, v16
    vand.vv   v8, v12, v16
    vor.vv    v8, v12, v16
    vxor.vv   v8, v12, v16
    vand.vi   v8, v12, 3
    vor.vi    v8, v12, 3
    vxor.vi   v8, v12, 3

    # Shifts + narrowing shifts (need careful EEW).
    vsll.vv   v8, v12, v16
    vsrl.vv   v8, v12, v16
    vsra.vv   v8, v12, v16
    vsll.vi   v8, v12, 4
    vsrl.vi   v8, v12, 4
    vsra.vi   v8, v12, 4

    # Multiply family.
    vmul.vv   v8, v12, v16
    vmul.vx   v8, v12, a2
    vmulh.vv  v8, v12, v16
    vmulhu.vv v8, v12, v16
    vmulhsu.vv v8, v12, v16
    vdivu.vv  v8, v12, v16
    vdiv.vv   v8, v12, v16
    vremu.vv  v8, v12, v16
    vrem.vv   v8, v12, v16

    # Integer FMA quadrants.
    vmacc.vv  v8, v12, v16
    vmacc.vx  v8, a2, v16
    vnmsac.vv v8, v12, v16
    vmadd.vv  v8, v12, v16
    vnmsub.vv v8, v12, v16

    # Widening arithmetic (writes wide; needs EEW headroom).
    vsetvli   a0, a1, e16, m1, ta, ma
    vwaddu.vv v8, v12, v16
    vwadd.vv  v8, v12, v16
    vwsubu.vv v8, v12, v16
    vwsub.vv  v8, v12, v16
    vwmul.vv  v8, v12, v16
    vwmulu.vv v8, v12, v16
    vwmulsu.vv v8, v12, v16
    vwmaccu.vv v8, v12, v16
    vwmacc.vv v8, v12, v16

    # Sign / zero extensions.
    vsetvli   a0, a1, e32, m1, ta, ma
    vsext.vf2 v8, v12
    vsext.vf4 v8, v12
    vsext.vf8 v8, v12
    vzext.vf2 v8, v12
    vzext.vf4 v8, v12
    vzext.vf8 v8, v12

    # Scalar moves.
    vmv.x.s   a0, v8
    vmv.s.x   v8, a0

    # Merge / vmv variants.
    vmv.v.v   v8, v12
    vmv.v.x   v8, a2
    vmv.v.i   v8, 5

    # Float family — SEW=32 from earlier.
    vfadd.vv   v8, v12, v16
    vfsub.vv   v8, v12, v16
    vfrsub.vf  v8, v12, fa0
    vfmul.vv   v8, v12, v16
    vfdiv.vv   v8, v12, v16
    vfrdiv.vf  v8, v12, fa0
    vfmin.vv   v8, v12, v16
    vfmax.vv   v8, v12, v16
    vfsgnj.vv  v8, v12, v16
    vfsgnjn.vv v8, v12, v16
    vfsgnjx.vv v8, v12, v16

    # Float FMA quadrants.
    vfmacc.vv  v8, v12, v16
    vfnmacc.vv v8, v12, v16
    vfmsac.vv  v8, v12, v16
    vfnmsac.vv v8, v12, v16
    vfmadd.vv  v8, v12, v16
    vfnmadd.vv v8, v12, v16
    vfmsub.vv  v8, v12, v16
    vfnmsub.vv v8, v12, v16

    # Float unary (conversion / sqrt / class).
    vfsqrt.v   v8, v12
    vfrsqrt7.v v8, v12
    vfrec7.v   v8, v12
    vfclass.v  v8, v12
    vfcvt.x.f.v   v8, v12
    vfcvt.xu.f.v  v8, v12
    vfcvt.f.x.v   v8, v12
    vfcvt.f.xu.v  v8, v12

    # Widening float (writes wider EEW).
    vsetvli   a0, a1, e16, m1, ta, ma
    vfwadd.vv  v8, v12, v16
    vfwsub.vv  v8, v12, v16
    vfwmul.vv  v8, v12, v16
    vfwmacc.vv v8, v12, v16

    ret
    .size   _rvv_m2_arith, .-_rvv_m2_arith
