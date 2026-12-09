// mycc: C 부분집합을 x86-64 어셈블리(GNU as, Intel 문법)로 바꾸는 교육용 컴파일러
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <errno.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct Type Type;
typedef struct Node Node;
typedef struct Member Member;
typedef struct Obj Obj;
typedef struct Token Token;

// ---------------- tokenize.c ----------------
typedef enum {
  TK_IDENT,   // 식별자
  TK_PUNCT,   // 구두점·연산자
  TK_KEYWORD, // 예약어
  TK_NUM,     // 정수 리터럴(문자 리터럴 포함)
  TK_STR,     // 문자열 리터럴
  TK_EOF,
} TokenKind;

struct Token {
  TokenKind kind;
  Token *next;
  long val;       // TK_NUM의 값
  char *loc;      // 소스에서 시작 위치
  int len;        // 토큰 길이
  char *str;      // TK_STR: 이스케이프를 풀고 끝에 '\0'을 붙인 내용
  int str_len;    // TK_STR: '\0' 포함 바이트 수
  int line;       // 줄 번호(1부터)
};

void error(char *fmt, ...);
void error_at(char *loc, char *fmt, ...);
void error_tok(Token *tok, char *fmt, ...);
bool equal(Token *tok, char *op);
Token *skip(Token *tok, char *op);
bool consume(Token **rest, Token *tok, char *str);
Token *tokenize(char *filename, char *input);
Token *tokenize_file(char *path);

// ---------------- parse.c ----------------
// 변수와 함수. 지역 변수, 전역 변수, 함수가 모두 Obj다.
struct Obj {
  Obj *next;
  char *name;
  Type *ty;
  bool is_local;

  int offset;         // 지역 변수: rbp에서의 거리

  bool is_function;
  bool is_definition; // 함수: 본문이 있는가
  char *init_data;    // 전역: 초기값 바이트(문자열 리터럴)
  bool has_init_val;  // 전역: 정수 초기값이 있는가
  long init_val;

  Obj *params;        // 함수
  Node *body;
  Obj *locals;
  int stack_size;
};

typedef enum {
  ND_ADD, ND_SUB, ND_MUL, ND_DIV, ND_MOD, ND_NEG,
  ND_EQ, ND_NE, ND_LT, ND_LE,
  ND_ASSIGN,
  ND_ADDR,      // 단항 &
  ND_DEREF,     // 단항 *
  ND_NOT,       // !
  ND_LOGAND,    // &&
  ND_LOGOR,     // ||
  ND_MEMBER,    // . (->는 파서가 (*p).m으로 바꾼다)
  ND_RETURN,
  ND_IF,
  ND_FOR,       // for와 while
  ND_BLOCK,
  ND_FUNCALL,
  ND_EXPR_STMT,
  ND_VAR,
  ND_NUM,
  ND_CAST,      // (타입) 식
  ND_BREAK,
  ND_CONTINUE,
} NodeKind;

struct Node {
  NodeKind kind;
  Node *next;     // 문장 목록, 인자 목록
  Type *ty;       // 식의 타입(add_type이 채운다)
  Token *tok;     // 오류 위치

  Node *lhs;
  Node *rhs;

  Node *cond;     // if, for
  Node *then;
  Node *els;
  Node *init;
  Node *inc;

  Node *body;     // 블록

  Member *member; // ND_MEMBER

  char *funcname; // ND_FUNCALL
  Node *args;
  Type *func_ret;

  Node *target;   // ND_BREAK, ND_CONTINUE: 빠져나갈 반복문
  int label;      // ND_FOR: 코드 생성 때 붙인 라벨 번호

  Obj *var;       // ND_VAR
  long val;       // ND_NUM
};

Obj *parse(Token *tok);

// ---------------- type.c ----------------
typedef enum { TY_CHAR, TY_INT, TY_LONG, TY_PTR, TY_ARRAY, TY_STRUCT } TypeKind;

struct Type {
  TypeKind kind;
  int size;        // sizeof 값
  int align;       // 정렬
  Type *base;      // 포인터·배열의 원소 타입
  int array_len;
  Member *members; // 구조체
  Token *name;     // 선언된 이름(declarator가 채운다)
  Type *ret;       // 함수 선언: 반환 타입
  Type *params;    // 함수 선언: 매개변수 타입 목록
  bool is_func;
  Type *next;
};

struct Member {
  Member *next;
  Type *ty;
  Token *name;
  int offset;
};

extern Type *ty_char;
extern Type *ty_int;
extern Type *ty_long;

bool is_integer(Type *ty);
Type *copy_type(Type *ty);
Type *pointer_to(Type *base);
Type *array_of(Type *base, int len);
Type *struct_type(void);
void add_type(Node *node);
int align_to(int n, int align);

// ---------------- fold.c ----------------
Node *fold(Node *node);
extern int fold_count;

// ---------------- codegen.c ----------------
void codegen(Obj *prog, FILE *out);

// ---------------- main.c ----------------
extern char *current_filename;
extern char *current_input;
