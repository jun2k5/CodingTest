int printf(char *fmt, ...);

char sieve[1000];   // 전역 배열은 0으로 채워진다(.zero)
int count;
long total = 0;

int main() {
  for (int i = 2; i < 1000; i = i + 1) {
    if (!sieve[i]) {
      count = count + 1;
      total = total + i;
      for (int j = i * i; j < 1000; j = j + i)
        sieve[j] = 1;
    }
  }
  printf("primes below 1000: %d, sum %ld\n", count, total);
  return 0;
}
