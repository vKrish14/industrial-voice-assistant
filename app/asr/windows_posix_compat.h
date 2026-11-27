/* Host-only MinGW compatibility for Oído's POSIX-aligned host buffers.
 * The Oído host CLI requests 16-byte alignment; Windows malloc already
 * guarantees max_align_t alignment on this supported 64-bit build. */
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static void *iva_aligned_ptrs[256];
static void *iva_aligned_raw[256];
static inline int iva_posix_memalign(void **out, size_t alignment, size_t size) {
    if (out == NULL || alignment < sizeof(void *) || (alignment & (alignment - 1)) != 0)
        return EINVAL;
    void *raw = malloc((size ? size : 1) + alignment - 1);
    if (raw == NULL) return ENOMEM;
    uintptr_t aligned = ((uintptr_t)raw + alignment - 1) & ~(uintptr_t)(alignment - 1);
    for (size_t i = 0; i < sizeof(iva_aligned_ptrs) / sizeof(iva_aligned_ptrs[0]); ++i) {
        if (iva_aligned_ptrs[i] == NULL) {
            iva_aligned_ptrs[i] = (void *)aligned;
            iva_aligned_raw[i] = raw;
            *out = (void *)aligned;
            return 0;
        }
    }
    free(raw);
    return ENOMEM;
}
static inline void iva_free(void *ptr) {
    if (ptr == NULL) return;
    for (size_t i = 0; i < sizeof(iva_aligned_ptrs) / sizeof(iva_aligned_ptrs[0]); ++i) {
        if (iva_aligned_ptrs[i] == ptr) {
            void *raw = iva_aligned_raw[i];
            iva_aligned_ptrs[i] = NULL;
            iva_aligned_raw[i] = NULL;
            free(raw);
            return;
        }
    }
    free(ptr);
}

#define posix_memalign iva_posix_memalign
#define free iva_free
