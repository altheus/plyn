/* Exercise the production interposer without GStreamer or a television. */
#define _GNU_SOURCE
#include <assert.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>

static int stock, paired, calls, drops;
static void *ordinary(const char *factory, const char *name) {
    (void)factory;
    (void)name;
    calls++;
    return &stock;
}
static void *lookup(void *handle, const char *symbol) {
    (void)handle;
    return !strcmp(symbol, "gst_element_factory_make") ? ordinary : NULL;
}
static void release(void *object) { assert(object == &paired); drops++; }
FILE *elogf;
#define dlsym lookup
#define FEL_TEST
#include "../src/fel.c"

int main(void) {
    assert(supported(1, 16, 2, "6.5.3", "o20n"));
    assert(!supported(1, 16, 3, "6.5.3", "o20n"));
    assert(!supported(1, 24, 2, "6.5.3", "o20n"));
    assert(!supported(2, 16, 2, "6.5.3", "o20n"));
    assert(!supported(1, 16, 2, "6.5.3", "unknown"));
    assert(!plx_fel_prepare());
    const char *p7 = "{\"profileId\":7}";
    assert(!plx_fel_arm(p7));
    assert(gst_element_factory_make("h265parse", "h265-parse") == &stock);
    drop = release;
    atomic_store(&reserved, &paired);
    assert(plx_fel_arm(p7));
    assert(gst_element_factory_make("h265parse", NULL) == &stock);
    assert(gst_element_factory_make("h264parse", "h265-parse") == &stock);
    assert(gst_element_factory_make("h265parse", "h265-parse") == &paired);
    assert(!gst_element_factory_make("h265parse", "h265-parse"));
    plx_fel_reset();
    assert(!drops);
    atomic_store(&reserved, &paired);
    assert(plx_fel_arm("{\"profileId\":8}"));
    assert(drops == 1);
    assert(gst_element_factory_make("h265parse", "h265-parse") == &stock);
    assert(calls == 4);
    puts("FEL: version, fallback, disarm, recursion and ownership passed");
}
