import re,subprocess,struct
s=open('b.c').read(); s=re.sub(r' asm\("[^"]*"\)','',s)
F=[('bink2w32.dll',[('BinkOpen',8),('BinkDoFrame',4),('BinkNextFrame',4),('BinkGoto',12),('BinkCopyToBuffer',28),('BinkGetError',0),('BinkClose',4)]),
 ('KERNEL32.dll',[(n,None) for n in 'GetEnvironmentVariableA CreateFileA WriteFile VirtualAlloc ExitProcess GetStdHandle'.split()])]
BASE=0x400000; RVA=0x1000
# layout: IAT, descriptors, names, then code at RVA 0x2000
iat=b'';desc=b'';names=b'';addr={}
total=sum(len(f)+1 for _,f in F)*4; doff=total; noff=doff+20*3
for dll,fs in F:
    first=RVA+len(iat)
    for n,a in fs:
        addr[n]=BASE+RVA+len(iat); iat+=struct.pack('<I',RVA+noff+len(names))
        nm=f'_{n}@{a}' if a is not None else n
        names+=b'\0\0'+nm.encode()+b'\0'; names+=b'\0'*(len(names)%2)
    iat+=b'\0'*4
    desc+=struct.pack('<5I',0,0,0,RVA+noff+len(names),first); names+=dll.encode()+b'\0'; names+=b'\0'*(len(names)%2)
desc+=b'\0'*20; blob=iat+desc+names; assert len(blob)<0x1000; blob=blob.ljust(0x1000,b'\0')
# turn the prototypes into function pointers stored in the IAT
for n,ad in addr.items():
    s,c=re.subn(r'S ((?:const char\*|void |int |u |P ?))\s*'+n+r'\(([^)]*)\);',lambda m:f'typedef S {m[1]} (*T_{n})({m[2]});\n#define {n} (*(T_{n}*){ad:#x})\n',s,count=1); assert c,n
open('b2.c','w').write(s)
subprocess.run('gcc -m32 -O1 -ffreestanding -fno-pic -fno-pie -fno-stack-protector -fno-asynchronous-unwind-tables -mstackrealign -fcf-protection=none -fno-builtin -c b2.c -o b2.o'.split(),check=True)
open('e.x','w').write('SECTIONS{ . = 0x402000; .all : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) } /DISCARD/ : { *(.note*) *(.comment) *(.eh_frame) } }')
subprocess.run('ld -m elf_i386 -T e.x -e start b2.o -o b2.elf'.split(),check=True)
subprocess.run('objcopy -O binary --set-section-flags .all=alloc,load,contents b2.elf b2.bin'.split(),check=True)
ent=int([l for l in subprocess.check_output(['nm','b2.elf'],text=True).splitlines() if l.endswith(' start')][0].split()[0],16)-BASE
blob+=open('b2.bin','rb').read()+b'\0'*0x2000; blob+=b'\0'*(-len(blob)%0x200)
vs=(len(blob)+0xfff)&~0xfff
h=b'MZ'.ljust(60,b'\0')+struct.pack('<I',64)+b'PE\0\0'+struct.pack('<HHIIIHH',0x14c,1,0,0,0,224,0x103)
h+=struct.pack('<HBBIIIIIIIIIHHHHHHIIIIHHIIIIII',0x10b,6,0,len(blob),0,0,ent,RVA,RVA,BASE,0x1000,0x200,4,0,0,0,4,0,0,RVA+vs,0x200,0,3,0,0x100000,0x10000,0x100000,0x1000,0,16)
h+=struct.pack('<II',0,0)+struct.pack('<II',RVA+doff,60)+b'\0'*(8*14)
h+=b'.all\0\0\0\0'+struct.pack('<IIIIIIHHI',vs,RVA,len(blob),0x200,0,0,0,0,0xE0000060)
open('b.exe','wb').write(h.ljust(0x200,b'\0')+blob)
