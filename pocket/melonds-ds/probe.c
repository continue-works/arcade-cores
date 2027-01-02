#include <libretro.h>
#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>
#include <unistd.h>
static void field(const char* v) {for(;v&&*v;v++)putchar((*v=='\t'||*v=='\n'||*v=='\r')?' ':*v);putchar('\t');}
static bool env(unsigned cmd,void *arg) {
    static char root[2048];
    if(cmd==9||cmd==31){*(const char**)arg=getcwd(root,sizeof(root));return true;}
    if(cmd==52){*(unsigned*)arg=2;return true;}
    if(cmd==18||cmd==10)return true;
    if(cmd!=67)return false;
    struct retro_core_options_v2* opts=arg;
    for(struct retro_core_option_v2_definition*d=opts->definitions;d->key;d++) {
        field(d->key);field(d->desc);field(d->info);field(d->default_value);
        for(int i=0;d->values[i].value;i++)field(d->values[i].value);
        puts("");
    }
    fflush(stdout); return true;
}
int main(int argc,char**argv) {
 void*h=dlopen(argv[1],RTLD_NOW);
 if(!h){fprintf(stderr,"%s\n",dlerror());return 1;}
 void (*set)(retro_environment_t)=dlsym(h,"retro_set_environment");
 void (*init)(void)=dlsym(h,"retro_init");
 bool (*load)(const struct retro_game_info*)=dlsym(h,"retro_load_game");
 set(env);init();
 FILE*f=fopen(argv[2],"rb");fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);void *data=malloc(n);fread(data,1,n,f);fclose(f);
 struct retro_game_info game={.path=argv[2],.data=data,.size=n};
 load(&game);return 0;
}
