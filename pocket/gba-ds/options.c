#include <libretro.h>
#include <stdio.h>
#include <dlfcn.h>
static bool env(unsigned cmd,void *arg){
 if(cmd==RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION){*(unsigned*)arg=2;return true;}
 if(cmd!=RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2) return false;
 const struct retro_core_options_v2 *opts=arg;
 for(struct retro_core_option_v2_definition *d=opts->definitions;d->key;d++){
 printf("%s\t%s\t%s\t%s",d->key,d->desc,d->info,d->default_value);
 for(int i=0;d->values[i].value;i++)printf("\t%s",d->values[i].value);puts("");
 }return true;}
int main(int argc,char**argv){
 void*h=dlopen(argv[1],RTLD_NOW);if(!h){puts(dlerror());return 1;}
 void(*set)(retro_environment_t)=dlsym(h,"retro_set_environment");
 set(env);return 0;}
