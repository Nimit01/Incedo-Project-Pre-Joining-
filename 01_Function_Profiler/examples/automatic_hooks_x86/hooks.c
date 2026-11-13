#include <windows.h>
#include "autoprof.h"

void __declspec(naked) __cdecl _penter(void)
{
    __asm {
        pushfd
        pushad
        mov eax, dword ptr [esp + 36]
        push eax
        call autoprof_hook_enter
        add esp, 4
        popad
        popfd
        ret
    }
}

void __declspec(naked) __cdecl _pexit(void)
{
    __asm {
        pushfd
        pushad
        call autoprof_hook_exit
        popad
        popfd
        ret
    }
}
