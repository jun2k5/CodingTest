// 02편: 정수 하나를 받아 그 값을 종료 코드로 돌려주는 프로그램의 어셈블리를 출력한다.
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
  if (argc != 2) {
    fprintf(stderr, "사용법: %s 정수\n", argv[0]);
    return 1;
  }
  printf("  .intel_syntax noprefix\n");
  printf("  .globl main\n");
  printf("main:\n");
  printf("  mov rax, %d\n", atoi(argv[1]));
  printf("  ret\n");
  return 0;
}
