#define _GNU_SOURCE
#include <stdint.h>
#include <signal.h>
#include <sys/time.h>
#include <ucontext.h>
#include <link.h>
#include <stdio.h>
#include <stdlib.h>
static volatile sig_atomic_t count;
static uintptr_t offsets[50000],base;
static int getbase(struct dl_phdr_info *obj, size_t size, void *opaque) {
  base=obj->dlpi_addr;
  return 1;
}
static void sample(int signo,siginfo_t *info,void *ctx) {
  if (count>=50000) return;
#ifdef __aarch64__
  offsets[count++]=((ucontext_t*)ctx)->uc_mcontext.pc-base;
#else
  offsets[count++]=((ucontext_t*)ctx)->uc_mcontext.gregs[REG_RIP]-base;
#endif
}
__attribute__((constructor)) static void start(void) {
  dl_iterate_phdr(getbase,NULL);
  struct sigaction sa={.sa_sigaction=sample,.sa_flags=SA_SIGINFO|SA_RESTART};
  sigemptyset(&sa.sa_mask);sigaction(SIGPROF,&sa,NULL);
  struct itimerval t={{0,1000},{0,1000}};
  setitimer(ITIMER_PROF,&t,NULL);
}
__attribute__((destructor)) static void finish(void) {
  struct itimerval t={0};setitimer(ITIMER_PROF,&t,NULL);
  FILE *f=fopen(getenv("SAMPLE_OUT"),"w");
  if(f){for(int i=0;i<count;i++)fprintf(f,"%lx\n",(long)offsets[i]);fclose(f);}
}
