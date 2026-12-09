// 04편: 사칙연산과 괄호를 재귀 하강 파서로 읽어 트리를 만들고, 스택 머신 방식으로 코드를 만든다.
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>

typedef enum { ND_ADD, ND_SUB, ND_MUL, ND_DIV, ND_NUM } NodeKind;

typedef struct Node Node;
struct Node {
  NodeKind kind;
  Node *lhs;
  Node *rhs;
  int val;
};

static char *p;   // 이 단계는 토큰 목록 없이 문자열을 바로 읽는다

static void skip_space(void) {
  while (isspace((unsigned char)*p))
    p++;
}

static Node *new_node(NodeKind kind, Node *lhs, Node *rhs) {
  Node *n = calloc(1, sizeof(Node));
  n->kind = kind;
  n->lhs = lhs;
  n->rhs = rhs;
  return n;
}

static Node *expr(void);

// primary = "(" expr ")" | num
static Node *primary(void) {
  skip_space();
  if (*p == '(') {
    p++;
    Node *n = expr();
    skip_space();
    if (*p != ')') {
      fprintf(stderr, "')'가 필요하다: %s\n", p);
      exit(1);
    }
    p++;
    return n;
  }
  if (!isdigit((unsigned char)*p)) {
    fprintf(stderr, "숫자가 필요하다: %s\n", p);
    exit(1);
  }
  Node *n = new_node(ND_NUM, NULL, NULL);
  n->val = (int)strtol(p, &p, 10);
  return n;
}

// mul = primary ("*" primary | "/" primary)*
static Node *mul(void) {
  Node *n = primary();
  for (;;) {
    skip_space();
    if (*p == '*') {
      p++;
      n = new_node(ND_MUL, n, primary());
    } else if (*p == '/') {
      p++;
      n = new_node(ND_DIV, n, primary());
    } else
      return n;
  }
}

// expr = mul ("+" mul | "-" mul)*
static Node *expr(void) {
  Node *n = mul();
  for (;;) {
    skip_space();
    if (*p == '+') {
      p++;
      n = new_node(ND_ADD, n, mul());
    } else if (*p == '-') {
      p++;
      n = new_node(ND_SUB, n, mul());
    } else
      return n;
  }
}

static void gen(Node *n) {
  if (n->kind == ND_NUM) {
    printf("  push %d\n", n->val);
    return;
  }
  gen(n->lhs);
  gen(n->rhs);
  printf("  pop rdi\n");   // 오른쪽
  printf("  pop rax\n");   // 왼쪽
  switch (n->kind) {
  case ND_ADD: printf("  add rax, rdi\n"); break;
  case ND_SUB: printf("  sub rax, rdi\n"); break;
  case ND_MUL: printf("  imul rax, rdi\n"); break;
  case ND_DIV:
    printf("  cqo\n");
    printf("  idiv rdi\n");
    break;
  default: break;
  }
  printf("  push rax\n");
}

int main(int argc, char **argv) {
  if (argc != 2) {
    fprintf(stderr, "사용법: %s 식\n", argv[0]);
    return 1;
  }
  p = argv[1];
  Node *n = expr();
  skip_space();
  if (*p) {
    fprintf(stderr, "남은 입력: %s\n", p);
    return 1;
  }
  printf("  .intel_syntax noprefix\n");
  printf("  .globl main\n");
  printf("main:\n");
  gen(n);
  printf("  pop rax\n");
  printf("  ret\n");
  return 0;
}
