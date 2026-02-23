# M3 — cross-lane data movement: vrgather, vslideup, vslidedown, vcompress,
# vfslide1up, vfslide1down, vrgatherei16, viota, vid.
#
# Spec: RVV 1.0 §16.3 / §16.4 / §16.5; viota/vid live in §15.8 / §15.9.
# Constructors in data/languages/rvv_misc.sinc + rvv_mask.sinc.
# Build:
#   riscv64-unknown-elf-as -march=rv64gcv -mabi=lp64d m3_permute.s -o m3_permute.o

    .text
    .globl  _rvv_m3_permute
    .type   _rvv_m3_permute, @function
_rvv_m3_permute:
    vsetvli   a0, a1, e32, m1, ta, ma

    # vrgather shapes.
    vrgather.vv  v8, v12, v16
    vrgather.vx  v8, v12, a2
    vrgather.vi  v8, v12, 3
    vrgatherei16.vv v8, v12, v16

    # vslideup / vslidedown shapes.
    vslideup.vx   v8, v12, a2
    vslideup.vi   v8, v12, 3
    vslidedown.vx v8, v12, a2
    vslidedown.vi v8, v12, 3

    # 1-up / 1-down with scalar (integer + FP variant).
    vslide1up.vx   v8, v12, a2
    vslide1down.vx v8, v12, a2
    vfslide1up.vf  v8, v12, fa0
    vfslide1down.vf v8, v12, fa0

    # vcompress.
    vcompress.vm v8, v12, v0

    # viota / vid (compute mask-positioned indices).
    viota.m   v8, v12
    vid.v     v8

    ret
    .size   _rvv_m3_permute, .-_rvv_m3_permute
