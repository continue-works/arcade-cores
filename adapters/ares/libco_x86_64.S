/*
 * Clean x86_64 cooperative thread swap assembly for libco (System V & Win64).
 * Copyright (c) 2026 Continue Arcade contributors.
 * SPDX-License-Identifier: ISC
 *
 * Replaces upstream libco/amd64.c's raw byte array with proper executable
 * .text assembly:
 *   - Safe under W^X / NX / DEP (zero mprotect, zero VirtualProtect, zero RWX)
 *   - Uses `ret` directly (no indirect `jmp`, CET shadow-stack friendly)
 *   - System V AMD64 (Linux/BSD/macOS): saves/restores rsp, rbp, rbx, r12-r15,
 *     emits `endbr64` landing pad and non-executable `.note.GNU-stack`
 *   - Win64 (Windows PE32+): saves/restores rsp, rbp, rsi, rdi, rbx, r12-r15,
 *     xmm6-xmm15 (unaligned-safe `movups`), and TEB/TIB StackBase/StackLimit
 *     at gs:[0x30] + 0x08..0x17 so Windows SEH and __chkstk stay valid
 *
 * Calling convention:
 *   System V: void co_swap_function(cothread_t target [%rdi], cothread_t prev [%rsi]);
 *   Win64:    void co_swap_function(cothread_t target [%rcx], cothread_t prev [%rdx]);
 */

#if defined(__APPLE__)
  #define CO_SYM(name) _##name
#else
  #define CO_SYM(name) name
#endif

.text
.p2align 4
.globl CO_SYM(co_swap_function)
#if defined(__ELF__)
.type CO_SYM(co_swap_function), @function
#endif
CO_SYM(co_swap_function):
#if defined(_WIN32)
  /* Win64 ABI: %rcx = target, %rdx = prev */
  movq %rsp, 0x00(%rdx)
  movq 0x00(%rcx), %rsp

  movq %rbp, 0x10(%rdx)
  movq %rsi, 0x18(%rdx)
  movq %rdi, 0x20(%rdx)
  movq %rbx, 0x28(%rdx)
  movq %r12, 0x30(%rdx)
  movq %r13, 0x38(%rdx)
  movq %r14, 0x40(%rdx)
  movq %r15, 0x48(%rdx)

  movups %xmm6,  0x50(%rdx)
  movups %xmm7,  0x60(%rdx)
  movups %xmm8,  0x70(%rdx)
  movups %xmm9,  0x80(%rdx)
  movups %xmm10, 0x90(%rdx)
  movups %xmm11, 0xa0(%rdx)
  movups %xmm12, 0xb0(%rdx)
  movups %xmm13, 0xc0(%rdx)
  movups %xmm14, 0xd0(%rdx)
  movups %xmm15, 0xe0(%rdx)

  movq 0x10(%rcx), %rbp
  movq 0x18(%rcx), %rsi
  movq 0x20(%rcx), %rdi
  movq 0x28(%rcx), %rbx
  movq 0x30(%rcx), %r12
  movq 0x38(%rcx), %r13
  movq 0x40(%rcx), %r14
  movq 0x48(%rcx), %r15

  movups 0x50(%rcx), %xmm6
  movups 0x60(%rcx), %xmm7
  movups 0x70(%rcx), %xmm8
  movups 0x80(%rcx), %xmm9
  movups 0x90(%rcx), %xmm10
  movups 0xa0(%rcx), %xmm11
  movups 0xb0(%rcx), %xmm12
  movups 0xc0(%rcx), %xmm13
  movups 0xd0(%rcx), %xmm14
  movups 0xe0(%rcx), %xmm15

  /* Swap Win64 TEB/TIB StackBase (gs:0x08) and StackLimit (gs:0x10) */
  movq %gs:0x30, %r8
  movups 0x08(%r8), %xmm0
  movups %xmm0, 0xf0(%rdx)
  movups 0xf0(%rcx), %xmm0
  movups %xmm0, 0x08(%r8)

  /* %rcx still holds target handle for co_entrypoint(cothread_t) */
  ret
#else
  /* System V AMD64 ABI: %rdi = target, %rsi = prev */
  endbr64

  movq %rsp, 0x00(%rsi)
  movq 0x00(%rdi), %rsp

  movq %rbp, 0x10(%rsi)
  movq %rbx, 0x18(%rsi)
  movq %r12, 0x20(%rsi)
  movq %r13, 0x28(%rsi)
  movq %r14, 0x30(%rsi)
  movq %r15, 0x38(%rsi)

  movq 0x10(%rdi), %rbp
  movq 0x18(%rdi), %rbx
  movq 0x20(%rdi), %r12
  movq 0x28(%rdi), %r13
  movq 0x30(%rdi), %r14
  movq 0x38(%rdi), %r15

  /* %rdi still holds target handle for co_entrypoint(cothread_t) */
  ret
#endif

#if defined(__ELF__)
.size CO_SYM(co_swap_function), . - CO_SYM(co_swap_function)

/* Non-executable stack marker */
.section .note.GNU-stack,"",@progbits
#endif
