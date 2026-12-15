/* The FLDB member checksum (ntg1/fldb_crc.py, ``update``) in C: the same value word for
 * word. Compiled into the library of the route search (ntg1/native.py); Python computes it
 * without (about 1.5 million words a second, against several hundred million here: a
 * build writes 4 GB of members again, 13 minutes of one core).
 *
 * The name carries a number: change the calculation and the number together, so that a
 * library built from an earlier source is not used for it.
 */
#include <stddef.h>
#include <stdint.h>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

EXPORT uint32_t ntg1_fldb_crc_1(uint32_t value, const unsigned char *data, size_t words)
{
    size_t i;
    for (i = 0; i < words; i++, data += 4) {
        uint32_t word = ((uint32_t)data[0] << 24) | ((uint32_t)data[1] << 16) | ((uint32_t)data[2] << 8) | (uint32_t)data[3];
        uint32_t carry = value & 0x80000000u;
        value <<= 1;
        if (carry)
            value ^= 0x04c11db7u;
        value += 0xc7u + word;
    }
    return value;
}
