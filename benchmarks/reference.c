// Independent C baseline for the benchmark, outside the Rattle proof.
#define _POSIX_C_SOURCE 200809L
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>

static bool edge(unsigned char ch) {
    return ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n' || ch == '\f';
}

static int digit(const int *base, size_t length, bool company) {
    int total = 0, weight = 2;
    while (length) {
        total += base[--length] * weight;
        ++weight;
        if (company && weight == 10) weight = 2;
    }
    int r = total % 11;
    return r < 2 ? 0 : 11 - r;
}

static bool check(const unsigned char *s, size_t len, bool company) {
    while (len && edge(s[len - 1])) --len;
    while (len && edge(*s)) {
        ++s;
        --len;
    }
    const char *mask = company ? "##.###.###/####-##" : "###.###.###-##";
    const size_t width = company ? 14 : 11;
    bool masked = len == strlen(mask);
    if (!masked && len != width) return false;
    int values[14];
    size_t n = 0;
    bool distinct = false;
    for (size_t i = 0; i < len; ++i) {
        int c = s[i];
        if (masked && mask[i] != '#') {
            if (c != mask[i]) return false;
            continue;
        }
        if (c >= 'a' && c <= 'z') c -= 32;
        bool letter = company && n < 12 && c >= 'A' && c <= 'Z';
        if (n >= width || (!letter && (c < '0' || c > '9'))) return false;
        values[n] = c - '0';
        if (values[n] != values[0]) distinct = true;
        ++n;
    }
    if (n != width || !distinct) return false;
    int first = digit(values, n - 2, company);
    int second = digit(values, n - 1, company);
    return first == values[n - 2] && second == values[n - 1];
}

int main(int argc, char **argv) {
    if (argc != 2 || (strcmp(argv[1], "cpf") && strcmp(argv[1], "cnpj"))) return 2;
    bool company = !strcmp(argv[1], "cnpj");
    char *line = NULL;
    size_t capacity = 0;
    ssize_t length;
    while ((length = getline(&line, &capacity, stdin)) >= 0) {
        bool ok = check((const unsigned char *)line, (size_t)length, company);
        if (puts(ok ? "VALID" : "INVALID") == EOF) {
            free(line);
            return 2;
        }
    }
    free(line);
    return !feof(stdin) || ferror(stdin) || fflush(stdout) == EOF ? 2 : 0;
}
