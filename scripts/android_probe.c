#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <libretro.h>

static const char *const exports[] = {
    "retro_init", "retro_deinit", "retro_api_version", "retro_get_system_info",
    "retro_get_system_av_info", "retro_set_environment", "retro_set_video_refresh",
    "retro_set_audio_sample", "retro_set_audio_sample_batch", "retro_set_input_poll",
    "retro_set_input_state", "retro_set_controller_port_device", "retro_reset", "retro_run",
    "retro_serialize_size", "retro_serialize", "retro_unserialize", "retro_cheat_reset",
    "retro_cheat_set", "retro_load_game", "retro_load_game_special", "retro_unload_game",
    "retro_get_region", "retro_get_memory_data", "retro_get_memory_size",
};

static const struct retro_core_options_v2 *collected;

static bool environment(unsigned cmd, void *data) {
    switch (cmd) {
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
        *(unsigned *)data = 2;
        return true;
    case RETRO_ENVIRONMENT_GET_LANGUAGE:
        *(unsigned *)data = RETRO_LANGUAGE_ENGLISH;
        return true;
    case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2:
        collected = data;
        return true;
    case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2_INTL:
        collected = ((const struct retro_core_options_v2_intl *)data)->us;
        return true;
    default:
        return false;
    }
}

static void quoted(const char *value) {
    putchar('"');
    if (value) {
        for (const unsigned char *p = (const unsigned char *)value; *p; p++) {
            if (*p == '"' || *p == '\\') printf("\\%c", *p);
            else if (*p < 0x20) printf("\\u%04x", *p);
            else putchar(*p);
        }
    }
    putchar('"');
}

static void english(const char *label) {
    fputs("{\"en\":", stdout);
    quoted(label);
    putchar('}');
}

static void settings(const struct retro_core_options_v2 *options) {
    fputs("{\"schema\":\"continue.settings.v1\",\"defaultLocale\":\"en\",\"groups\":[",stdout);
    if (options->categories) for (size_t n = 0; options->categories[n].key; ++n) {
        const struct retro_core_option_v2_category *cat = &options->categories[n];
        if (n) putchar(',');
        fputs("{\"id\":", stdout); quoted(cat->key);
        fputs(",\"title\":", stdout); english(cat->desc);
        fputs(",\"description\":", stdout); english(cat->info);
        putchar('}');
    }
    fputs("],\"settings\":[",stdout);
    for (size_t n = 0; options->definitions[n].key; ++n) {
        const struct retro_core_option_v2_definition *def = &options->definitions[n];
        if (n) putchar(',');
        fputs("{\"id\":", stdout); quoted(def->key);
        fputs(",\"group\":",stdout);
        if (def->category_key) quoted(def->category_key); else fputs("null",stdout);
        fputs(",\"type\":\"choice\",\"title\":", stdout); english(def->desc ? def->desc : def->key);
        fputs(",\"description\":", stdout); english(def->info);
        fputs(",\"default\":", stdout); quoted(def->default_value ? def->default_value : def->values[0].value);
        fputs(",\"choices\":[", stdout);
        for (size_t j = 0; j < RETRO_NUM_CORE_OPTION_VALUES_MAX && def->values[j].value; ++j) {
            const struct retro_core_option_value *v = &def->values[j];
            if (j) putchar(',');
            fputs("{\"value\":", stdout); quoted(v->value);
            fputs(",\"label\":",stdout); english(v->label ? v->label : v->value);
            putchar('}');
        }
        fputs("]}",stdout);
    }
    fputs("]}",stdout);
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    void *library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!library) { fprintf(stderr,"%s\n",dlerror()); return 3; }
    for (size_t i = 0; i < sizeof(exports)/sizeof(*exports); ++i) {
        if (!dlsym(library, exports[i])) { fprintf(stderr,"missing %s\n",exports[i]); return 4; }
    }
    unsigned (*version)(void) = dlsym(library, "retro_api_version");
    void (*info)(struct retro_system_info *) = dlsym(library, "retro_get_system_info");
    void (*set_environment)(retro_environment_t) = dlsym(library,"retro_set_environment");
    if (version() != RETRO_API_VERSION) return 5;
    struct retro_system_info sys = {0};
    info(&sys);
    set_environment(environment);
    if (!collected || !collected->definitions || !collected->definitions->key) return 6;
    printf("{\"abi\":{\"retro_api_version\":%u,\"library_name\":",version());
    quoted(sys.library_name); fputs(",\"library_version\":", stdout); quoted(sys.library_version);
    fputs(",\"valid_extensions\":",stdout); quoted(sys.valid_extensions);
    fputs(",\"exported_symbols\":[",stdout);
    for (size_t i = 0; i < sizeof(exports)/sizeof(*exports); ++i) {
        if (i) putchar(',');
        quoted(exports[i]);
    }
    fputs("]},\"settings\":",stdout);
    settings(collected);
    puts("}");
    dlclose(library);
    return 0;
}
