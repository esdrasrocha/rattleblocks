// Synthetic test fixture only. No registration data or files are read.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const unsigned flags[8] = {0, 1, 2, 4, 8, 16, 32, 55};

static unsigned digit(unsigned weighted) {
    return (10 * weighted % 11) % 10;
}

static void emit(unsigned i) {
    unsigned x = 100000000u + i;
    if (x == 111111111u) x = 200000000u; // skip an all-identical base
    unsigned first = 0, second = 0;
    char row[128];
    for (unsigned j = 0; j < 9; ++j) {
        unsigned d = x % 10;
        row[8 - j] = (char)('0' + d);
        first += d * (j + 2);
        second += d * (j + 3);
        x /= 10;
    }
    unsigned a = digit(first), b = digit(second + 2 * a);
    unsigned mask = flags[i % 8];
    row[9] = (char)('0' + a);
    row[10] = (char)('0' + ((b + (mask & 1)) % 10));
    row[11] = 0;
    const char *name = (mask & 2) ? "" : "Demo Person";
    const char *ref = (mask & 4) ? "" : ((mask & 8) ? "Demo Person Extra" : "Demo Person");
    const char *place = (mask & 16) ? "42:4106902" : "41:4106902";
    printf("%s|%s|%s|%s|%u\n", row, name, ref, place, (mask & 32) ? 0u : 1u);
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    unsigned n = (unsigned)strtoul(argv[2], NULL, 10);
    if (!n || n > 100000000) return 2;
    if (strcmp(argv[1], "generate") == 0) {
        for (unsigned i = 0; i < n; ++i) emit(i);
        return fflush(stdout) || ferror(stdout);
    }
    if (strcmp(argv[1], "check") != 0) return 2;
    char line[24], want[8][12];
    for (int j = 0; j < 8; ++j) snprintf(want[j], sizeof want[j], "%u\n", flags[j]);
    for (unsigned i = 0; i < n; ++i) {
        if (!fgets(line, sizeof line, stdin) || strcmp(line, want[i % 8]) != 0) {
            fprintf(stderr, "Mismatch at row %u\n", i);
            return 1;
        }
    }
    return getchar() == EOF && !ferror(stdin) ? 0 : 1;
}
