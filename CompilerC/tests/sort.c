int printf(char *fmt, ...);

int swap(int *a, int *b) {
  int t = *a;
  *a = *b;
  *b = t;
  return 0;
}

// 퀵 정렬(로무토 분할)
int partition(int *a, int lo, int hi) {
  int pivot = a[hi];
  int i = lo;
  for (int j = lo; j < hi; j = j + 1) {
    if (a[j] < pivot) {
      swap(&a[i], &a[j]);
      i = i + 1;
    }
  }
  swap(&a[i], &a[hi]);
  return i;
}

int quicksort(int *a, int lo, int hi) {
  if (lo >= hi)
    return 0;
  int p = partition(a, lo, hi);
  quicksort(a, lo, p - 1);
  quicksort(a, p + 1, hi);
  return 0;
}

int main() {
  int a[12];
  int seed = 12345;
  for (int i = 0; i < 12; i = i + 1) {
    seed = (seed * 1103 + 12345) % 1000;
    a[i] = seed - 500;
  }
  quicksort(a, 0, 11);
  for (int i = 0; i < 12; i = i + 1)
    printf("%d ", a[i]);
  printf("\n");
  int *p = a;
  int *q = &a[11];
  printf("q - p = %ld, sizeof(a) = %ld\n", q - p, sizeof(a));
  return 0;
}
