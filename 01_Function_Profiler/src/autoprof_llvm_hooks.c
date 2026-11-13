#include "autoprof.h"

#if defined(__clang__) || defined(__GNUC__)
#define AUTOPROF_NO_INSTRUMENT __attribute__((no_instrument_function))
#else
#define AUTOPROF_NO_INSTRUMENT
#endif

__declspec(dllexport) void AUTOPROF_NO_INSTRUMENT
__cyg_profile_func_enter(void *function_address, void *call_site)
{
    (void)call_site;
    autoprof_hook_enter(function_address);
}

__declspec(dllexport) void AUTOPROF_NO_INSTRUMENT
__cyg_profile_func_exit(void *function_address, void *call_site)
{
    (void)function_address;
    (void)call_site;
    autoprof_hook_exit();
}
