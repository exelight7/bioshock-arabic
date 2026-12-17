typedef unsigned u; typedef void*P;
#define S __attribute__((stdcall))
S P BinkOpen(const char*,u) asm("_BinkOpen@8"); S int BinkDoFrame(P) asm("_BinkDoFrame@4"); S void BinkNextFrame(P) asm("_BinkNextFrame@4"); S void BinkGoto(P,u,int) asm("_BinkGoto@12");
S int BinkCopyToBuffer(P,P,int,u,u,u,u) asm("_BinkCopyToBuffer@28"); S const char*BinkGetError(void) asm("_BinkGetError@0"); S void BinkClose(P) asm("_BinkClose@4");
S u GetEnvironmentVariableA(const char*,char*,u); S P CreateFileA(const char*,u,u,P,u,u,P); S int WriteFile(P,const void*,u,u*,P);
S P VirtualAlloc(P,u,u,u); S void ExitProcess(u); S P GetStdHandle(u);
static void say(const char*s){u n=0,w;while(s[n])n++;WriteFile(GetStdHandle(-11),s,n,&w,0);}
static char in[1024],out[1024],st[32];
/* IN=movie OUT=raw STEP=frames between samples, GOTO=1 seeks between samples */
S void start(void){u w,step=0,i,k=0;char g[4];
 GetEnvironmentVariableA("IN",in,1024);GetEnvironmentVariableA("OUT",out,1024);GetEnvironmentVariableA("STEP",st,32);
 for(i=0;st[i];i++)step=step*10+st[i]-48;
 int go=GetEnvironmentVariableA("GOTO",g,4);
 u*b=BinkOpen(in,0x80000);if(!b){say(BinkGetError());ExitProcess(1);}
 u W=b[0],H=b[1],N=b[2];
 P o=CreateFileA(out,0x40000000,0,0,2,0,0);char*m=VirtualAlloc(0,W*H*4,0x3000,4);
 for(i=1;i<=N;i++){
  if(go&&i>1){i+=step-1;if(i>N)break;BinkGoto(b,i,0);}
  BinkDoFrame(b);
  if((i-1)%step==0){BinkCopyToBuffer(b,m,W*4,H,0,0,3);WriteFile(o,m,W*H*4,&w,0);k++;}
  if(!go)BinkNextFrame(b);}
 say("ok\n");ExitProcess(0);}
