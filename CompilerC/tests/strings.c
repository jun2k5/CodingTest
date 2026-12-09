int printf(char *fmt, ...);

int my_strlen(char *s) {
  int n = 0;
  while (s[n])
    n = n + 1;
  return n;
}

int reverse(char *s) {
  int n = my_strlen(s);
  for (int i = 0; i < n / 2; i = i + 1) {
    char t = s[i];
    s[i] = s[n - 1 - i];
    s[n - 1 - i] = t;
  }
  return n;
}

int count_char(char *s, char c) {
  int k = 0;
  for (; *s; s = s + 1)
    if (*s == c)
      k = k + 1;
  return k;
}

int main() {
  char buf[16];
  char *src = "compiler";
  for (int i = 0; i < 9; i = i + 1)
    buf[i] = src[i];
  printf("%s %d\n", buf, my_strlen(buf));
  reverse(buf);
  printf("%s\n", buf);
  printf("tab[\t] quote[\"] backslash[\\]\n");
  printf("'%c' %d %d\n", 'A' + 2, 'a', '\n');
  printf("%d\n", count_char("banana", 'a'));
  char c = 200;               // char는 부호 있는 1바이트: 200은 -56이 된다
  printf("%d\n", c);
  printf("%ld %ld\n", sizeof("abc"), sizeof(buf));
  return 0;
}
