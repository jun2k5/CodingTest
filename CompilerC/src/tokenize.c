#include "mycc.h"

char *current_filename;
char *current_input;

void error(char *fmt, ...) {
  va_list ap;
  va_start(ap, fmt);
  vfprintf(stderr, fmt, ap);
  fprintf(stderr, "\n");
  exit(1);
}

// 오류 위치의 줄을 찾아 "파일:줄: 내용"과 ^ 표시를 찍는다.
static void verror_at(char *loc, char *fmt, va_list ap) {
  char *line = loc;
  while (current_input < line && line[-1] != '\n')
    line--;
  char *end = loc;
  while (*end && *end != '\n')
    end++;

  int line_no = 1;
  for (char *p = current_input; p < line; p++)
    if (*p == '\n')
      line_no++;

  int indent = fprintf(stderr, "%s:%d: ", current_filename, line_no);
  fprintf(stderr, "%.*s\n", (int)(end - line), line);
  int pos = (int)(loc - line) + indent;
  fprintf(stderr, "%*s^ ", pos, "");
  vfprintf(stderr, fmt, ap);
  fprintf(stderr, "\n");
  exit(1);
}

void error_at(char *loc, char *fmt, ...) {
  va_list ap;
  va_start(ap, fmt);
  verror_at(loc, fmt, ap);
}

void error_tok(Token *tok, char *fmt, ...) {
  va_list ap;
  va_start(ap, fmt);
  verror_at(tok->loc, fmt, ap);
}

bool equal(Token *tok, char *op) {
  return (int)strlen(op) == tok->len && memcmp(tok->loc, op, tok->len) == 0;
}

// 기대한 토큰이면 건너뛰고, 아니면 오류로 멈춘다.
Token *skip(Token *tok, char *op) {
  if (!equal(tok, op))
    error_tok(tok, "'%s'가 필요하다", op);
  return tok->next;
}

bool consume(Token **rest, Token *tok, char *str) {
  if (equal(tok, str)) {
    *rest = tok->next;
    return true;
  }
  *rest = tok;
  return false;
}

static Token *new_token(TokenKind kind, char *start, char *end) {
  Token *tok = calloc(1, sizeof(Token));
  tok->kind = kind;
  tok->loc = start;
  tok->len = (int)(end - start);
  return tok;
}

static bool startswith(char *p, char *q) {
  return strncmp(p, q, strlen(q)) == 0;
}

static bool is_ident1(char c) {
  return isalpha((unsigned char)c) || c == '_';
}

static bool is_ident2(char c) {
  return is_ident1(c) || isdigit((unsigned char)c);
}

// 긴 연산자부터 본다(최장 일치).
static int read_punct(char *p) {
  static char *kw[] = {"...", "==", "!=", "<=", ">=", "->", "&&", "||"};
  for (int i = 0; i < (int)(sizeof(kw) / sizeof(*kw)); i++)
    if (startswith(p, kw[i]))
      return (int)strlen(kw[i]);
  return ispunct((unsigned char)*p) ? 1 : 0;
}

static bool is_keyword(Token *tok) {
  static char *kw[] = {"return", "if", "else", "for", "while", "int", "char",
                       "long", "sizeof", "struct", "break", "continue"};
  for (int i = 0; i < (int)(sizeof(kw) / sizeof(*kw)); i++)
    if (equal(tok, kw[i]))
      return true;
  return false;
}

static int read_escaped_char(char **new_pos, char *p) {
  *new_pos = p + 1;
  switch (*p) {
  case 'a': return '\a';
  case 'b': return '\b';
  case 't': return '\t';
  case 'n': return '\n';
  case 'v': return '\v';
  case 'f': return '\f';
  case 'r': return '\r';
  case '0': return 0;
  default: return *p;   // \\, \', \" 등은 그 글자 자체
  }
}

static Token *read_string_literal(char *start) {
  char *p = start + 1;
  char *end = p;
  for (; *end != '"'; end++) {
    if (*end == '\n' || *end == '\0')
      error_at(start, "문자열이 닫히지 않았다");
    if (*end == '\\')
      end++;
  }
  // 이스케이프를 풀면 길이는 줄기만 하므로 원문 길이만큼 잡으면 충분하다.
  char *buf = calloc(1, end - p + 1);
  int len = 0;
  while (p < end) {
    if (*p == '\\')
      buf[len++] = (char)read_escaped_char(&p, p + 1);
    else
      buf[len++] = *p++;
  }
  Token *tok = new_token(TK_STR, start, end + 1);
  tok->str = buf;
  tok->str_len = len + 1;
  return tok;
}

static Token *read_char_literal(char *start) {
  char *p = start + 1;
  if (*p == '\0' || *p == '\n')
    error_at(start, "문자 리터럴이 닫히지 않았다");
  int c;
  if (*p == '\\')
    c = read_escaped_char(&p, p + 1);
  else
    c = (unsigned char)*p++;
  if (*p != '\'')
    error_at(start, "문자 리터럴에는 한 글자만 쓸 수 있다");
  Token *tok = new_token(TK_NUM, start, p + 1);
  tok->val = (char)c;   // char는 부호 있는 타입으로 다룬다(gcc x86-64 기본과 같다)
  return tok;
}

static void add_line_numbers(Token *tok) {
  char *p = current_input;
  int n = 1;
  for (; tok; tok = tok->next) {
    while (p < tok->loc) {
      if (*p == '\n')
        n++;
      p++;
    }
    tok->line = n;
  }
}

Token *tokenize(char *filename, char *p) {
  current_filename = filename;
  current_input = p;
  Token head = {0};
  Token *cur = &head;

  while (*p) {
    if (startswith(p, "//")) {
      p += 2;
      while (*p && *p != '\n')
        p++;
      continue;
    }
    if (startswith(p, "/*")) {
      char *q = strstr(p + 2, "*/");
      if (!q)
        error_at(p, "주석이 닫히지 않았다");
      p = q + 2;
      continue;
    }
    if (isspace((unsigned char)*p)) {
      p++;
      continue;
    }
    if (isdigit((unsigned char)*p)) {
      char *q = p;
      errno = 0;
      long val = strtol(p, &p, 10);
      if (errno == ERANGE)
        error_at(q, "정수가 long 범위를 넘는다");
      if (is_ident1(*p))
        error_at(p, "숫자 뒤에 글자가 붙었다");
      cur = cur->next = new_token(TK_NUM, q, p);
      cur->val = val;
      continue;
    }
    if (*p == '"') {
      cur = cur->next = read_string_literal(p);
      p += cur->len;
      continue;
    }
    if (*p == '\'') {
      cur = cur->next = read_char_literal(p);
      p += cur->len;
      continue;
    }
    if (is_ident1(*p)) {
      char *start = p;
      while (is_ident2(*p))
        p++;
      cur = cur->next = new_token(TK_IDENT, start, p);
      if (is_keyword(cur))
        cur->kind = TK_KEYWORD;
      continue;
    }
    int n = read_punct(p);
    if (n) {
      cur = cur->next = new_token(TK_PUNCT, p, p + n);
      p += n;
      continue;
    }
    error_at(p, "알 수 없는 문자");
  }
  cur = cur->next = new_token(TK_EOF, p, p);
  add_line_numbers(head.next);
  return head.next;
}

static char *read_file(char *path) {
  FILE *fp = strcmp(path, "-") == 0 ? stdin : fopen(path, "r");
  if (!fp)
    error("%s를 열 수 없다: %s", path, strerror(errno));
  char *buf;
  size_t buflen;
  FILE *out = open_memstream(&buf, &buflen);
  char tmp[4096];
  size_t n;
  while ((n = fread(tmp, 1, sizeof(tmp), fp)) > 0)
    fwrite(tmp, 1, n, out);
  if (fp != stdin)
    fclose(fp);
  fflush(out);
  if (buflen == 0 || buf[buflen - 1] != '\n')
    fputc('\n', out);   // 마지막 줄이 줄바꿈으로 끝나게 맞춘다
  fputc('\0', out);
  fclose(out);
  return buf;
}

Token *tokenize_file(char *path) {
  return tokenize(path, read_file(path));
}
