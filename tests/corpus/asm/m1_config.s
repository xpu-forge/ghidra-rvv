# M1 — RVV 1.0 vector configuration (vsetvli / vsetivli / vsetvl)
#
# Spec: RVV 1.0 §6 "Configuration-Setting Instructions".
# Build:
#   riscv64-unknown-elf-as -march=rv64gcv -mabi=lp64d m1_config.s -o m1_config.o
#
# Every constructor in data/languages/rvv_config.sinc has a corresponding
# representative encoding here. Used as the objdump oracle for Ghidra disasm
# parity in tests/test_objdump_validation.py.

    .text
    .globl  _rvv_m1_config
    .type   _rvv_m1_config, @function
_rvv_m1_config:
    # vsetvli — bit31=0 form, immediate vtype encoding
    vsetvli   a0, a1, e8, m1, ta, ma
    vsetvli   a0, a1, e16, m1, ta, ma
    vsetvli   a0, a1, e32, m1, ta, ma
    vsetvli   a0, a1, e64, m1, ta, ma
    vsetvli   a0, a1, e8, m2, ta, ma
    vsetvli   a0, a1, e16, m4, ta, ma
    vsetvli   a0, a1, e32, m8, ta, ma
    vsetvli   a0, a1, e8, mf2, ta, ma
    vsetvli   a0, a1, e8, mf4, ta, ma
    vsetvli   a0, a1, e8, mf8, ta, ma
    vsetvli   a0, a1, e32, m1, tu, mu
    vsetvli   a0, a1, e32, m1, tu, ma
    vsetvli   a0, a1, e32, m1, ta, mu

    # vsetivli — bits[31:30]=11 form, immediate AVL + immediate vtype
    vsetivli  a0, 0,  e8,  m1, ta, ma
    vsetivli  a0, 4,  e16, m2, ta, ma
    vsetivli  a0, 8,  e32, m4, ta, ma
    vsetivli  a0, 16, e64, m8, ta, ma
    vsetivli  a0, 31, e8,  mf2, ta, ma

    # vsetvl — register-vtype form, funct7=0x40
    vsetvl    a0, a1, a2
    vsetvl    x0, x0, a2
    vsetvl    t0, t1, t2

    ret
    .size   _rvv_m1_config, .-_rvv_m1_config
