/*
 * Clean ARM64 cooperative thread swap assembly for libco.
 * Copyright (c) 2026 Continue Arcade contributors.
 * SPDX-License-Identifier: ISC
 *
 * Replaces upstream libco/aarch64.c's raw uint32_t[] code-in-data array with
 * proper executable .text assembly:
 *   - Safe under Apple macOS/iOS W^X (no mprotect, no data-in-text tricks)
 *   - Uses `hint #34` (bti c) entry pad and `ret` return for ARMv8.5+ BTI
 *     and Android NDK `-mbranch-protection=standard` compatibility
 *   - Emits ELF `.note.gnu.property` BTI/PAC feature flags and non-executable
 *     `.note.GNU-stack` on Linux/Android ELF targets
 *
 * Calling convention:
 *   void co_swap_function(cothread_t target [x0], cothread_t prev [x1]);
 */

#if defined(__APPLE__)
  #define CO_SYM(name) _##name
#else
  #define CO_SYM(name) name
#endif

.text
.p2align 2
.globl CO_SYM(co_swap_function)
#if defined(__ELF__)
.type CO_SYM(co_swap_function), %function
#endif
CO_SYM(co_swap_function):
  /* BTI c landing pad (NOP on pre-ARMv8.5 CPUs) */
  hint #34

  /* Save caller SP and LR into prev[0..1], restore target SP and LR */
  mov x16, sp
  stp x16, x30, [x1, #0]
  ldp x16, x30, [x0, #0]
  mov sp, x16

  /* Save/restore callee-saved GPRs x19..x29 */
  stp x19, x20, [x1, #16]
  ldp x19, x20, [x0, #16]
  stp x21, x22, [x1, #32]
  ldp x21, x22, [x0, #32]
  stp x23, x24, [x1, #48]
  ldp x23, x24, [x0, #48]
  stp x25, x26, [x1, #64]
  ldp x25, x26, [x0, #64]
  stp x27, x28, [x1, #80]
  ldp x27, x28, [x0, #80]
  str x29,      [x1, #96]
  ldr x29,      [x0, #96]

  /* Save/restore callee-saved SIMD/FP registers d8..d15 */
  stp d8,  d9,  [x1, #112]
  ldp d8,  d9,  [x0, #112]
  stp d10, d11, [x1, #128]
  ldp d10, d11, [x0, #128]
  stp d12, d13, [x1, #144]
  ldp d12, d13, [x0, #144]
  stp d14, d15, [x1, #160]
  ldp d14, d15, [x0, #160]

  /* Return to target x30 (BTI-safe; x0 preserves target handle for co_entrypoint) */
  ret

#if defined(__ELF__)
.size CO_SYM(co_swap_function), . - CO_SYM(co_swap_function)

/* Non-executable stack marker */
.section .note.GNU-stack,"",%progbits

/* GNU property note advertising AArch64 BTI (0x1) + PAC (0x2) compatibility */
.section .note.gnu.property,"a",%note
.p2align 3
.long 4                   /* n_namesz: "GNU\0" */
.long 16                  /* n_descsz */
.long 5                   /* NT_GNU_PROPERTY_TYPE_0 */
.asciz "GNU"
.p2align 3
.long 0xc0000000          /* GNU_PROPERTY_AARCH64_FEATURE_1_AND */
.long 4                   /* pr_datasz */
.long 3                   /* BTI (1) | PAC (2) */
.long 0                   /* padding */
#endif
