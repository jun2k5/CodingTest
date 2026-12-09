// 03편: "5+20-4" 같은 덧셈·뺄셈 식을 토큰으로 나눠 어셈블리로 바꾼다.
#include <ctype.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef enum { TK_PUNCT, TK_NUM, TK_EOF } TokenKind;

typedef struct Token Token;
struct Token {
  TokenKind kind;
  Token *next;
  int val;
  char *loc;
  int len;
};

static char *input;

static void error_at(char *loc, char *fmt, ...) {
  va_list ap;
  va_start(ap, fmt);
  int pos = (int)(loc - input);
  fprintf(stderr, "%s\n", input);
  fprintf(stderr, "%*s^ ", pos, "");
  vfprintf(stderr, fmt, ap);
  fprintf(stderr, "\n");
  exit(1);
}

static bool equal(Token *tok, char *op) {
  return tok->len == (int)strlen(op) && memcmp(tok->loc, op, tok->len) == 0;
}

static int get_number(Token *tok) {
  if (tok->kind != TK_NUM)
    error_at(tok->loc, "숫자가 필요하다");
  return tok->val;
}

static Token *new_token(TokenKind kind, char *start, char *end) {
  Token *tok = calloc(1, sizeof(Token));
  tok->kind = kind;
  tok->loc = start;
  tok->len = (int)(end - start);
  return tok;
}

static Token *tokenize(char *p) {
  Token head = {0};
  Token *cur = &head;
  while (*p) {
    if (isspace((unsigned char)*p)) {
      p++;
      continue;
    }
    if (isdigit((unsigned char)*p)) {
      cur = cur->next = new_token(TK_NUM, p, p);
      char *q = p;
      cur->val = (int)strtol(p, &p, 10);
      cur->len = (int)(p - q);
      continue;
    }
    if (*p == '+' || *p == '-') {
      cur = cur->next = new_token(TK_PUNCT, p, p + 1);
      p++;
      continue;
    }
    error_at(p, "토큰으로 나눌 수 없다");
  }
  cur = cur->next = new_token(TK_EOF, p, p);
  return head.next;
}

int main(int argc, char **argv) {
  if (argc != 2) {
    fprintf(stderr, "사용법: %s 식\n", argv[0]);
    return 1;
  }
  input = argv[1];
  Token *tok = tokenize(input);

  printf("  .intel_syntax noprefix\n");
  printf("  .globl main\n");
  printf("main:\n");
  printf("  mov rax, %d\n", get_number(tok));
  tok = tok->next;
  while (tok->kind != TK_EOF) {
    if (equal(tok, "+")) {
      printf("  add rax, %d\n", get_number(tok->next));
      tok = tok->next->next;
      continue;
    }
    if (!equal(tok, "-"))
      error_at(tok->loc, "+ 또는 -가 필요하다");
    printf("  sub rax, %d\n", get_number(tok->next));
    tok = tok->next->next;
  }
  printf("  ret\n");
  return 0;
}
