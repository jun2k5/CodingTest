#include "mycc.h"

// 재귀 하강 파서. 문법 규칙 하나가 함수 하나다.
//
// program       = (function-def | global-var | struct-decl ";")*
// declspec      = "char" | "int" | "long" | struct-decl
// declarator    = "*"* ident type-suffix
// type-suffix   = "(" func-params | "[" num "]" type-suffix | ε
// compound-stmt = (declaration | stmt)* "}"
// stmt          = "return" expr ";" | "if" "(" expr ")" stmt ("else" stmt)?
//               | "for" "(" (declaration | expr? ";") expr? ";" expr? ")" stmt
//               | "while" "(" expr ")" stmt | "break" ";" | "continue" ";"
//               | "{" compound-stmt | expr? ";"
// expr          = assign
// assign        = logor ("=" assign)?
// logor         = logand ("||" logand)*
// logand        = equality ("&&" equality)*
// equality      = relational ("==" relational | "!=" relational)*
// relational    = add ("<" add | "<=" add | ">" add | ">=" add)*
// add           = mul ("+" mul | "-" mul)*
// mul           = cast ("*" cast | "/" cast | "%" cast)*
// cast          = "(" type-name ")" cast | unary
// unary         = ("+" | "-" | "*" | "&" | "!") cast | "sizeof" unary
//               | "sizeof" "(" type-name ")" | postfix
// postfix       = primary ("[" expr "]" | "." ident | "->" ident)*
// primary       = "(" expr ")" | ident ("(" args? ")")? | str | num

// ---- 스코프 ----
typedef struct VarScope VarScope;
struct VarScope {
  VarScope *next;
  char *name;
  Obj *var;
};

typedef struct TagScope TagScope;
struct TagScope {
  TagScope *next;
  char *name;
  Type *ty;
};

typedef struct Scope Scope;
struct Scope {
  Scope *next;
  VarScope *vars;
  TagScope *tags;
};

static Scope *scope = &(Scope){0};
static Obj *locals;    // 지금 파싱 중인 함수의 지역 변수
static Obj *globals;   // 전역 변수와 함수
static Node *current_loop;   // break·continue가 가리킬 가장 안쪽 반복문

static void enter_scope(void) {
  Scope *sc = calloc(1, sizeof(Scope));
  sc->next = scope;
  scope = sc;
}

static void leave_scope(void) {
  scope = scope->next;
}

static char *get_ident(Token *tok) {
  if (tok->kind != TK_IDENT)
    error_tok(tok, "식별자가 필요하다");
  return strndup(tok->loc, tok->len);
}

static Obj *find_var(Token *tok) {
  for (Scope *sc = scope; sc; sc = sc->next)
    for (VarScope *v = sc->vars; v; v = v->next)
      if (equal(tok, v->name))
        return v->var;
  return NULL;
}

static Type *find_tag(Token *tok) {
  for (Scope *sc = scope; sc; sc = sc->next)
    for (TagScope *t = sc->tags; t; t = t->next)
      if (equal(tok, t->name))
        return t->ty;
  return NULL;
}

static void push_scope(char *name, Obj *var, Token *tok) {
  for (VarScope *v = scope->vars; v; v = v->next)
    if (strcmp(v->name, name) == 0 && !(var->is_function && v->var->is_function))
      error_tok(tok, "%s가 이 스코프에 이미 선언됐다", name);
  VarScope *vs = calloc(1, sizeof(VarScope));
  vs->name = name;
  vs->var = var;
  vs->next = scope->vars;
  scope->vars = vs;
}

static Obj *new_var(char *name, Type *ty) {
  Obj *var = calloc(1, sizeof(Obj));
  var->name = name;
  var->ty = ty;
  return var;
}

static Obj *new_lvar(char *name, Type *ty, Token *tok) {
  Obj *var = new_var(name, ty);
  var->is_local = true;
  var->next = locals;
  locals = var;
  push_scope(name, var, tok);
  return var;
}

static Obj *new_gvar(char *name, Type *ty, Token *tok) {
  Obj *var = new_var(name, ty);
  var->next = globals;
  globals = var;
  push_scope(name, var, tok);
  return var;
}

static Obj *new_string_literal(char *data, int len) {
  static int id = 0;
  char *name = calloc(1, 20);
  sprintf(name, ".L.str.%d", id++);
  Obj *var = new_var(name, array_of(ty_char, len));
  var->init_data = data;
  var->next = globals;
  globals = var;
  return var;
}

// ---- 노드 만들기 ----
static Node *new_node(NodeKind kind, Token *tok) {
  Node *node = calloc(1, sizeof(Node));
  node->kind = kind;
  node->tok = tok;
  return node;
}

static Node *new_binary(NodeKind kind, Node *lhs, Node *rhs, Token *tok) {
  Node *node = new_node(kind, tok);
  node->lhs = lhs;
  node->rhs = rhs;
  return node;
}

static Node *new_unary(NodeKind kind, Node *expr, Token *tok) {
  Node *node = new_node(kind, tok);
  node->lhs = expr;
  return node;
}

static Node *new_num(long val, Token *tok) {
  Node *node = new_node(ND_NUM, tok);
  node->val = val;
  return node;
}

static Node *new_var_node(Obj *var, Token *tok) {
  Node *node = new_node(ND_VAR, tok);
  node->var = var;
  return node;
}

// C에서 + 는 피연산자 타입에 따라 뜻이 다르다.
//   정수 + 정수     → 덧셈
//   포인터 + 정수   → 주소 + 정수 * sizeof(원소)
static Node *new_add(Node *lhs, Node *rhs, Token *tok) {
  add_type(lhs);
  add_type(rhs);
  if (is_integer(lhs->ty) && is_integer(rhs->ty))
    return new_binary(ND_ADD, lhs, rhs, tok);
  if (lhs->ty->base && rhs->ty->base)
    error_tok(tok, "포인터끼리는 더할 수 없다");
  if (!lhs->ty->base) {   // 정수 + 포인터 → 포인터 + 정수
    Node *t = lhs;
    lhs = rhs;
    rhs = t;
  }
  rhs = new_binary(ND_MUL, rhs, new_num(lhs->ty->base->size, tok), tok);
#ifndef REPRODUCE_BUG_20
  add_type(rhs);   // 위 노드에 타입을 미리 붙이므로 add_type이 이 MUL까지 내려오지 않는다(20편)
#endif
  Node *node = new_binary(ND_ADD, lhs, rhs, tok);
  node->ty = lhs->ty->kind == TY_ARRAY ? pointer_to(lhs->ty->base) : lhs->ty;
  return node;
}

//   포인터 - 정수   → 주소 - 정수 * sizeof(원소)
//   포인터 - 포인터 → (주소 차이) / sizeof(원소), 결과는 long
static Node *new_sub(Node *lhs, Node *rhs, Token *tok) {
  add_type(lhs);
  add_type(rhs);
  if (is_integer(lhs->ty) && is_integer(rhs->ty))
    return new_binary(ND_SUB, lhs, rhs, tok);
  if (lhs->ty->base && is_integer(rhs->ty)) {
    rhs = new_binary(ND_MUL, rhs, new_num(lhs->ty->base->size, tok), tok);
#ifndef REPRODUCE_BUG_20
    add_type(rhs);
#endif
    Node *node = new_binary(ND_SUB, lhs, rhs, tok);
    node->ty = lhs->ty->kind == TY_ARRAY ? pointer_to(lhs->ty->base) : lhs->ty;
    return node;
  }
  if (lhs->ty->base && rhs->ty->base) {
    Node *node = new_binary(ND_SUB, lhs, rhs, tok);
    node->ty = ty_long;
    return new_binary(ND_DIV, node, new_num(lhs->ty->base->size, tok), tok);
  }
  error_tok(tok, "정수에서 포인터를 뺄 수 없다");
  return NULL;
}

// ---- 선언 ----
static Type *declspec(Token **rest, Token *tok);
static Type *declarator(Token **rest, Token *tok, Type *ty);
static Node *compound_stmt(Token **rest, Token *tok);
static Node *stmt(Token **rest, Token *tok);
static Node *expr(Token **rest, Token *tok);
static Node *assign(Token **rest, Token *tok);
static Node *logor(Token **rest, Token *tok);
static Node *logand(Token **rest, Token *tok);
static Node *equality(Token **rest, Token *tok);
static Node *relational(Token **rest, Token *tok);
static Node *add(Token **rest, Token *tok);
static Node *mul(Token **rest, Token *tok);
static Node *cast(Token **rest, Token *tok);
static Node *unary(Token **rest, Token *tok);
static Node *postfix(Token **rest, Token *tok);
static Node *primary(Token **rest, Token *tok);

static bool is_typename(Token *tok) {
  return equal(tok, "char") || equal(tok, "int") || equal(tok, "long") || equal(tok, "struct");
}

static long const_expr(Token **rest, Token *tok) {
  Node *node = fold(logor(rest, tok));
  if (node->kind != ND_NUM)
    error_tok(tok, "상수식이 필요하다");
  return node->val;
}

// struct-members = (declspec declarator ("," declarator)* ";")* "}"
static void struct_members(Token **rest, Token *tok, Type *ty) {
  Member head = {0};
  Member *cur = &head;
  while (!equal(tok, "}")) {
    Type *base = declspec(&tok, tok);
    bool first = true;
    while (!consume(&tok, tok, ";")) {
      if (!first)
        tok = skip(tok, ",");
      first = false;
      Member *mem = calloc(1, sizeof(Member));
      mem->ty = declarator(&tok, tok, base);
      mem->name = mem->ty->name;
      cur = cur->next = mem;
    }
  }
  *rest = tok->next;
  ty->members = head.next;
}

// 구조체 배치: 멤버마다 자기 정렬에 맞춰 놓고, 전체 크기는 가장 큰 정렬의 배수로 맞춘다.
static Type *struct_decl(Token **rest, Token *tok) {
  Token *tag = NULL;
  if (tok->kind == TK_IDENT) {
    tag = tok;
    tok = tok->next;
  }
  if (tag && !equal(tok, "{")) {
    Type *ty = find_tag(tag);
    if (!ty)
      error_tok(tag, "알 수 없는 구조체 struct %.*s", tag->len, tag->loc);
    *rest = tok;
    return ty;
  }
  Type *ty = struct_type();
  // 멤버를 읽기 전에 태그를 먼저 등록한다. struct Node { struct Node *next; } 처럼
  // 자기 자신을 가리키는 포인터 멤버를 쓸 수 있게 하려는 것이다.
  if (tag) {
    TagScope *sc = calloc(1, sizeof(TagScope));
    sc->name = strndup(tag->loc, tag->len);
    sc->ty = ty;
    sc->next = scope->tags;
    scope->tags = sc;
  }
  struct_members(rest, tok->next, ty);
  int offset = 0;
  for (Member *mem = ty->members; mem; mem = mem->next) {
    offset = align_to(offset, mem->ty->align);
    mem->offset = offset;
    offset += mem->ty->size;
    if (ty->align < mem->ty->align)
      ty->align = mem->ty->align;
  }
  ty->size = align_to(offset, ty->align);
  return ty;
}

static Type *declspec(Token **rest, Token *tok) {
  if (equal(tok, "char")) {
    *rest = tok->next;
    return ty_char;
  }
  if (equal(tok, "int")) {
    *rest = tok->next;
    return ty_int;
  }
  if (equal(tok, "long")) {
    *rest = tok->next;
    return ty_long;
  }
  if (equal(tok, "struct"))
    return struct_decl(rest, tok->next);
  error_tok(tok, "타입 이름이 필요하다");
  return NULL;
}

// func-params = ("void" | param ("," param)* ("," "...")?)? ")"
static Type *func_params(Token **rest, Token *tok, Type *ret) {
  Type head = {0};
  Type *cur = &head;
  if (equal(tok, "void") && equal(tok->next, ")")) {
    *rest = tok->next->next;
    Type *fn = calloc(1, sizeof(Type));
    fn->is_func = true;
    fn->ret = ret;
    return fn;
  }
  while (!equal(tok, ")")) {
    if (cur != &head)
      tok = skip(tok, ",");
    if (equal(tok, "...")) {   // 가변 인자는 받아 두기만 한다
      tok = tok->next;
      break;
    }
    Type *base = declspec(&tok, tok);
    Type *ty = declarator(&tok, tok, base);
    if (ty->kind == TY_ARRAY) {   // 매개변수의 배열 타입은 포인터로 바뀐다
      Token *name = ty->name;
      ty = pointer_to(ty->base);
      ty->name = name;
    }
    cur = cur->next = copy_type(ty);
  }
  *rest = skip(tok, ")");
  Type *fn = calloc(1, sizeof(Type));
  fn->is_func = true;
  fn->ret = ret;
  fn->params = head.next;
  return fn;
}

static Type *type_suffix(Token **rest, Token *tok, Type *ty) {
  if (equal(tok, "("))
    return func_params(rest, tok->next, ty);
  if (equal(tok, "[")) {
    if (tok->next->kind != TK_NUM)
      error_tok(tok->next, "배열 크기는 정수 리터럴이어야 한다");
    int len = (int)tok->next->val;
    tok = skip(tok->next->next, "]");
    ty = type_suffix(rest, tok, ty);   // int a[2][3]: 3짜리 배열 2개
    return array_of(ty, len);
  }
  *rest = tok;
  return ty;
}

static Type *declarator(Token **rest, Token *tok, Type *ty) {
  while (consume(&tok, tok, "*"))
    ty = pointer_to(ty);
  if (tok->kind != TK_IDENT)
    error_tok(tok, "변수 이름이 필요하다");
  Token *name = tok;
  ty = copy_type(type_suffix(rest, tok->next, ty));
  ty->name = name;
  return ty;
}

// type-name = declspec "*"* ("[" num "]")*   (sizeof(int *) 같은 곳에 쓴다)
static Type *type_name(Token **rest, Token *tok) {
  Type *ty = declspec(&tok, tok);
  while (consume(&tok, tok, "*"))
    ty = pointer_to(ty);
  while (equal(tok, "[")) {
    int len = (int)tok->next->val;
    tok = skip(tok->next->next, "]");
    ty = array_of(ty, len);
  }
  *rest = tok;
  return ty;
}

// declaration = declspec (declarator ("=" expr)? ("," declarator ("=" expr)?)*)? ";"
// int a = 1, *p = &a;  →  a = 1; p = &a; 를 차례로 하는 블록
static Node *declaration(Token **rest, Token *tok) {
  Type *base = declspec(&tok, tok);
  Node head = {0};
  Node *cur = &head;
  int i = 0;
  while (!equal(tok, ";")) {
    if (i++ > 0)
      tok = skip(tok, ",");
    Type *ty = declarator(&tok, tok, base);
    if (ty->is_func)
      error_tok(ty->name, "함수 안에서 함수를 선언할 수 없다");
    Obj *var = new_lvar(get_ident(ty->name), ty, ty->name);
    if (!equal(tok, "="))
      continue;
    Node *lhs = new_var_node(var, ty->name);
    Node *rhs = assign(&tok, tok->next);
    Node *node = new_binary(ND_ASSIGN, lhs, rhs, tok);
    cur = cur->next = new_unary(ND_EXPR_STMT, node, tok);
  }
  Node *node = new_node(ND_BLOCK, tok);
  node->body = head.next;
  *rest = tok->next;
  return node;
}

// ---- 문장 ----
static Node *stmt(Token **rest, Token *tok) {
  if (equal(tok, "return")) {
    Node *node = new_node(ND_RETURN, tok);
    node->lhs = expr(&tok, tok->next);
    *rest = skip(tok, ";");
    return node;
  }
  if (equal(tok, "if")) {
    Node *node = new_node(ND_IF, tok);
    tok = skip(tok->next, "(");
    node->cond = expr(&tok, tok);
    tok = skip(tok, ")");
    node->then = stmt(&tok, tok);
    if (equal(tok, "else"))
      node->els = stmt(&tok, tok->next);
    *rest = tok;
    return node;
  }
  if (equal(tok, "for")) {
    Node *node = new_node(ND_FOR, tok);
    tok = skip(tok->next, "(");
    enter_scope();   // for (int i = 0; ...) 의 i는 for 안에서만 보인다
    if (is_typename(tok)) {
      node->init = declaration(&tok, tok);
    } else if (!equal(tok, ";")) {
      node->init = new_unary(ND_EXPR_STMT, expr(&tok, tok), tok);
      tok = skip(tok, ";");
    } else {
      tok = tok->next;
    }
    if (!equal(tok, ";"))
      node->cond = expr(&tok, tok);
    tok = skip(tok, ";");
    if (!equal(tok, ")"))
      node->inc = expr(&tok, tok);
    tok = skip(tok, ")");
    Node *outer = current_loop;
    current_loop = node;
    node->then = stmt(rest, tok);
    current_loop = outer;
    leave_scope();
    return node;
  }
  if (equal(tok, "while")) {
    Node *node = new_node(ND_FOR, tok);
    tok = skip(tok->next, "(");
    node->cond = expr(&tok, tok);
    tok = skip(tok, ")");
    Node *outer = current_loop;
    current_loop = node;
    node->then = stmt(rest, tok);
    current_loop = outer;
    return node;
  }
  if (equal(tok, "break") || equal(tok, "continue")) {
    if (!current_loop)
      error_tok(tok, "반복문 밖에서 %.*s를 썼다", tok->len, tok->loc);
    Node *node = new_node(equal(tok, "break") ? ND_BREAK : ND_CONTINUE, tok);
    node->target = current_loop;
    *rest = skip(tok->next, ";");
    return node;
  }
  if (equal(tok, "{"))
    return compound_stmt(rest, tok->next);
  if (equal(tok, ";")) {
    *rest = tok->next;
    return new_node(ND_BLOCK, tok);
  }
  Node *node = new_unary(ND_EXPR_STMT, expr(&tok, tok), tok);
  *rest = skip(tok, ";");
  return node;
}

static Node *compound_stmt(Token **rest, Token *tok) {
  Node *node = new_node(ND_BLOCK, tok);
  Node head = {0};
  Node *cur = &head;
  enter_scope();
  while (!equal(tok, "}")) {
    if (tok->kind == TK_EOF)
      error_tok(tok, "블록을 닫는 '}'가 없다");
    if (is_typename(tok))
      cur = cur->next = declaration(&tok, tok);
    else
      cur = cur->next = stmt(&tok, tok);
    add_type(cur);
  }
  leave_scope();
  node->body = head.next;
  *rest = tok->next;
  return node;
}

// ---- 식 ----
static Node *expr(Token **rest, Token *tok) {
  return assign(rest, tok);
}

static Node *assign(Token **rest, Token *tok) {
  Node *node = logor(&tok, tok);
  if (equal(tok, "="))
    return new_binary(ND_ASSIGN, node, assign(rest, tok->next), tok);
  *rest = tok;
  return node;
}

static Node *logor(Token **rest, Token *tok) {
  Node *node = logand(&tok, tok);
  while (equal(tok, "||")) {
    Token *start = tok;
    node = new_binary(ND_LOGOR, node, logand(&tok, tok->next), start);
  }
  *rest = tok;
  return node;
}

static Node *logand(Token **rest, Token *tok) {
  Node *node = equality(&tok, tok);
  while (equal(tok, "&&")) {
    Token *start = tok;
    node = new_binary(ND_LOGAND, node, equality(&tok, tok->next), start);
  }
  *rest = tok;
  return node;
}

static Node *equality(Token **rest, Token *tok) {
  Node *node = relational(&tok, tok);
  for (;;) {
    Token *start = tok;
    if (equal(tok, "=="))
      node = new_binary(ND_EQ, node, relational(&tok, tok->next), start);
    else if (equal(tok, "!="))
      node = new_binary(ND_NE, node, relational(&tok, tok->next), start);
    else {
      *rest = tok;
      return node;
    }
  }
}

// a > b 는 b < a 로, a >= b 는 b <= a 로 바꿔 노드 종류를 줄인다.
static Node *relational(Token **rest, Token *tok) {
  Node *node = add(&tok, tok);
  for (;;) {
    Token *start = tok;
    if (equal(tok, "<"))
      node = new_binary(ND_LT, node, add(&tok, tok->next), start);
    else if (equal(tok, "<="))
      node = new_binary(ND_LE, node, add(&tok, tok->next), start);
    else if (equal(tok, ">"))
      node = new_binary(ND_LT, add(&tok, tok->next), node, start);
    else if (equal(tok, ">="))
      node = new_binary(ND_LE, add(&tok, tok->next), node, start);
    else {
      *rest = tok;
      return node;
    }
  }
}

static Node *add(Token **rest, Token *tok) {
  Node *node = mul(&tok, tok);
  for (;;) {
    Token *start = tok;
    if (equal(tok, "+"))
      node = new_add(node, mul(&tok, tok->next), start);
    else if (equal(tok, "-"))
      node = new_sub(node, mul(&tok, tok->next), start);
    else {
      *rest = tok;
      return node;
    }
  }
}

static Node *mul(Token **rest, Token *tok) {
  Node *node = cast(&tok, tok);
  for (;;) {
    Token *start = tok;
    if (equal(tok, "*"))
      node = new_binary(ND_MUL, node, cast(&tok, tok->next), start);
    else if (equal(tok, "/"))
      node = new_binary(ND_DIV, node, cast(&tok, tok->next), start);
    else if (equal(tok, "%"))
      node = new_binary(ND_MOD, node, cast(&tok, tok->next), start);
    else {
      *rest = tok;
      return node;
    }
  }
}

// (타입) 식: 값을 그 타입으로 바꾼다. 정수는 크기에 맞게 자르거나 부호를 늘린다.
static Node *cast(Token **rest, Token *tok) {
  if (equal(tok, "(") && is_typename(tok->next)) {
    Token *start = tok;
    Type *ty = type_name(&tok, tok->next);
    tok = skip(tok, ")");
    Node *node = new_unary(ND_CAST, cast(rest, tok), start);
    add_type(node->lhs);
    node->ty = copy_type(ty);
    return node;
  }
  return unary(rest, tok);
}

static Node *unary(Token **rest, Token *tok) {
  if (equal(tok, "+"))
    return cast(rest, tok->next);
  if (equal(tok, "-"))
    return new_unary(ND_NEG, cast(rest, tok->next), tok);
  if (equal(tok, "&"))
    return new_unary(ND_ADDR, cast(rest, tok->next), tok);
  if (equal(tok, "*"))
    return new_unary(ND_DEREF, cast(rest, tok->next), tok);
  if (equal(tok, "!"))
    return new_unary(ND_NOT, cast(rest, tok->next), tok);
  if (equal(tok, "sizeof")) {
    if (equal(tok->next, "(") && is_typename(tok->next->next)) {
      Type *ty = type_name(&tok, tok->next->next);
      *rest = skip(tok, ")");
      return new_num(ty->size, tok);
    }
    Node *node = unary(rest, tok->next);
    add_type(node);
    return new_num(node->ty->size, tok);   // sizeof는 실행하지 않고 타입 크기로 바뀐다
  }
  return postfix(rest, tok);
}

static Member *get_struct_member(Type *ty, Token *tok) {
  for (Member *mem = ty->members; mem; mem = mem->next)
    if (mem->name->len == tok->len && !strncmp(mem->name->loc, tok->loc, tok->len))
      return mem;
  error_tok(tok, "그런 멤버가 없다");
  return NULL;
}

static Node *struct_ref(Node *lhs, Token *tok) {
  add_type(lhs);
  if (lhs->ty->kind != TY_STRUCT)
    error_tok(lhs->tok, "구조체가 아니다");
  Node *node = new_unary(ND_MEMBER, lhs, tok);
  node->member = get_struct_member(lhs->ty, tok);
  return node;
}

static Node *postfix(Token **rest, Token *tok) {
  Node *node = primary(&tok, tok);
  for (;;) {
    if (equal(tok, "[")) {   // a[i] 는 *(a + i) 다
      Token *start = tok;
      Node *idx = expr(&tok, tok->next);
      tok = skip(tok, "]");
      node = new_unary(ND_DEREF, new_add(node, idx, start), start);
      continue;
    }
    if (equal(tok, ".")) {
      node = struct_ref(node, tok->next);
      tok = tok->next->next;
      continue;
    }
    if (equal(tok, "->")) {  // p->m 은 (*p).m 이다
      node = new_unary(ND_DEREF, node, tok);
      node = struct_ref(node, tok->next);
      tok = tok->next->next;
      continue;
    }
    *rest = tok;
    return node;
  }
}

// funcall = ident "(" (assign ("," assign)*)? ")"
static Node *funcall(Token **rest, Token *tok) {
  Token *start = tok;
  tok = tok->next->next;
  Node head = {0};
  Node *cur = &head;
  int nargs = 0;
  while (!equal(tok, ")")) {
    if (cur != &head)
      tok = skip(tok, ",");
    cur = cur->next = assign(&tok, tok);
    add_type(cur);
    nargs++;
  }
  if (nargs > 6)
    error_tok(start, "인자는 6개까지만 지원한다");
  *rest = skip(tok, ")");
  Node *node = new_node(ND_FUNCALL, start);
  node->funcname = strndup(start->loc, start->len);
  node->args = head.next;
  Obj *fn = find_var(start);
  if (fn && !fn->is_function)
    error_tok(start, "함수가 아니다");
  node->func_ret = fn ? fn->ty->ret : ty_int;   // 선언 없는 함수는 int를 돌려준다고 본다(C89 방식)
  return node;
}

static Node *primary(Token **rest, Token *tok) {
  if (equal(tok, "(")) {
    Node *node = expr(&tok, tok->next);
    *rest = skip(tok, ")");
    return node;
  }
  if (tok->kind == TK_IDENT) {
    if (equal(tok->next, "("))
      return funcall(rest, tok);
    Obj *var = find_var(tok);
    if (!var)
      error_tok(tok, "선언되지 않은 변수");
    *rest = tok->next;
    return new_var_node(var, tok);
  }
  if (tok->kind == TK_STR) {
    Obj *var = new_string_literal(tok->str, tok->str_len);
    *rest = tok->next;
    return new_var_node(var, tok);
  }
  if (tok->kind == TK_NUM) {
    Node *node = new_num(tok->val, tok);
    *rest = tok->next;
    return node;
  }
  error_tok(tok, "식이 필요하다");
  return NULL;
}

// ---- 최상위 ----
static Token *function(Token *tok, Type *ty) {
  Obj *fn = find_var(ty->name);
  if (!fn || !fn->is_function) {
    fn = new_gvar(get_ident(ty->name), ty, ty->name);
    fn->is_function = true;
  }
  if (equal(tok, ";"))           // 선언만 있는 함수(프로토타입)
    return tok->next;
  if (fn->is_definition)
    error_tok(ty->name, "함수를 두 번 정의했다");
  fn->is_definition = true;
  fn->ty = ty;

  locals = NULL;
  enter_scope();
  // 매개변수를 지역 변수로 만든다. 거꾸로 넣어야 locals 목록에서 첫 매개변수가 앞에 온다.
  Type *params[6];
  int n = 0;
  for (Type *t = ty->params; t; t = t->next) {
    if (n == 6)
      error_tok(t->name, "매개변수는 6개까지만 지원한다");
    params[n++] = t;
  }
  for (int i = n - 1; i >= 0; i--)
    new_lvar(get_ident(params[i]->name), params[i], params[i]->name);
  fn->params = locals;

  tok = skip(tok, "{");
  fn->body = compound_stmt(&tok, tok);
  fn->locals = locals;
  leave_scope();
  return tok;
}

static Token *global_variable(Token *tok, Type *base, Type *ty) {
  bool first = true;
  for (;;) {
    if (!first) {
      tok = skip(tok, ",");
      ty = declarator(&tok, tok, base);
    }
    first = false;
    Obj *var = new_gvar(get_ident(ty->name), ty, ty->name);
    if (equal(tok, "=")) {
      if (!is_integer(ty))
        error_tok(tok, "전역 변수 초기값은 정수 타입에만 지원한다");
      var->has_init_val = true;
      var->init_val = const_expr(&tok, tok->next);
    }
    if (equal(tok, ";"))
      return tok->next;
  }
}

Obj *parse(Token *tok) {
  globals = NULL;
  while (tok->kind != TK_EOF) {
    Type *base = declspec(&tok, tok);
    if (equal(tok, ";")) {           // struct S { ... };
      tok = tok->next;
      continue;
    }
    Type *ty = declarator(&tok, tok, base);
    if (ty->is_func)
      tok = function(tok, ty);
    else
      tok = global_variable(tok, base, ty);
  }
  return globals;
}
