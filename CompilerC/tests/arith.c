int printf(char *fmt, ...);

long big = 3000000000;

int main() {
  printf("%d %d %d %d\n", 7 / 2, -7 / 2, 7 % -2, -7 % 2);
  printf("%ld %ld\n", big * 3, big / 7);
  int a = 2147483647;
  long b = a;
  printf("%ld\n", b + 1);
  printf("%d %d %d\n", 1 < 2 && 2 < 3, 0 || !5, -(-3));
  int x = 10;
  int *px = &x;
  *px = *px * 3 + 1;
  printf("%d\n", x);
  printf("%d\n", (1 + 2) * (3 + 4) - 10 / 3);
  return 0;
}
