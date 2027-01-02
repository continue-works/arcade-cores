/*
 * Clean ARM64 libco C wrapper pairing with libco_aarch64.S.
 * Copyright (c) 2026 Continue Arcade contributors.
 * SPDX-License-Identifier: ISC
 */

#include <libco/libco.h>

#include <stdalign.h>
#include <stdint.h>
#include <stdlib.h>

#ifdef __cplusplus
extern "C" {
#endif

extern void co_swap_function(cothread_t target, cothread_t prev);

#if defined(LIBCO_MP)
static __thread alignas(16) uintptr_t co_active_buffer[64];
static __thread cothread_t co_active_handle = 0;
#else
static alignas(16) uintptr_t co_active_buffer[64];
static cothread_t co_active_handle = 0;
#endif

static void co_entrypoint(cothread_t handle) {
  uintptr_t* buffer = (uintptr_t*)handle;
  void (*entrypoint)(void) = (void (*)(void))buffer[2];
  entrypoint();
  abort();
}

cothread_t co_active(void) {
  if(!co_active_handle) co_active_handle = &co_active_buffer;
  return co_active_handle;
}

cothread_t co_derive(void* memory, unsigned int size, void (*entrypoint)(void)) {
  uintptr_t* handle;
  if(!co_active_handle) co_active_handle = &co_active_buffer;

  if((handle = (uintptr_t*)memory)) {
    unsigned int offset = (size & ~15u);
    uintptr_t* p = (uintptr_t*)((unsigned char*)handle + offset);
    handle[0]  = (uintptr_t)p;              /* sp */
    handle[1]  = (uintptr_t)co_entrypoint;  /* x30 (lr) */
    handle[2]  = (uintptr_t)entrypoint;     /* initial entry */
    handle[12] = (uintptr_t)p;              /* x29 (fp) */
  }

  return handle;
}

cothread_t co_create(unsigned int size, void (*entrypoint)(void)) {
  void* memory = malloc(size);
  if(!memory) return (cothread_t)0;
  return co_derive(memory, size, entrypoint);
}

void co_delete(cothread_t handle) {
  free(handle);
}

void co_switch(cothread_t handle) {
  cothread_t co_previous_handle = co_active_handle;
  co_active_handle = handle;
  co_swap_function(handle, co_previous_handle);
}

int co_serializable(void) {
  return 1;
}

#ifdef __cplusplus
}
#endif
