int printf(char *fmt, ...);

int main() {
  // break와 continue: 3의 배수는 건너뛰고, 합이 100을 넘으면 멈춘다
  int sum = 0;
  int i = 0;
  while (1) {
    i = i + 1;
    if (i % 3 == 0)
      continue;
    sum = sum + i;
    if (sum > 100)
      break;
  }
  printf("i=%d sum=%d\n", i, sum);
  for (int a = 1; a <= 3; a = a + 1) {
    for (int b = 1; b <= 3; b = b + 1) {
      if (b == a)
        continue;
      printf("(%d,%d) ", a, b);
    }
  }
  printf("\n");
  return 0;
}
