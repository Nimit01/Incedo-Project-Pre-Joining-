#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    unsigned char *buffer = (unsigned char *)malloc(8);
    if (buffer == NULL) {
        fputs("malloc failed\n", stderr);
        return 1;
    }

    buffer[0] = 0x11;
    free(buffer);

    /* Intentional use-after-free fixture: AddressSanitizer should report this. */
    buffer[0] = 0x42;
    return 0;
}
