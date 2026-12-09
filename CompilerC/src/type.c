#include "mycc.h"

Type *ty_char = &(Type){.kind = TY_CHAR, .size = 1, .align = 1};
Type *ty_int = &(Type){.kind = TY_INT, .size = 4, .align = 4};
Type *ty_long = &(Type){.kind = TY_LONG, .size = 8, .align = 8};

bool is_integer(Type *ty) {
  return ty->kind == TY_CHAR || ty->kind == TY_INT || ty->kind == TY_LONG;
}

int align_to(int n, int align) {
  return (n + align - 1) / align * align;
}

Type *copy_type(Type *ty) {
  Type *ret = calloc(1, sizeof(Type));
  *ret = *ty;
  return ret;
}

Type *pointer_to(Type *base) {
  Type *ty = calloc(1, sizeof(Type));
  ty->kind = TY_PTR;
  ty->size = 8;
  ty->align = 8;
  ty->base = base;
  return ty;
}

Type *array_of(Type *base, int len) {
  Type *ty = calloc(1, sizeof(Type));
  ty->kind = TY_ARRAY;
  ty->size = base->size * len;
  ty->align = base->align;
  ty->base = base;
  ty->array_len = len;
  return ty;
}

Type *struct_type(void) {
  Type *ty = calloc(1, sizeof(Type));
  ty->kind = TY_STRUCT;
  ty->align = 1;
  return ty;
}

// 두 정수 피연산자의 공통 타입. 이 컴파일러는 int보다 작은 타입을 int로 올리고,
// 한쪽이 long이면 long으로 맞춘다(일반 산술 변환의 일부만 구현).
static Type *common_int(Type *a, Type *b) {
  if (a->kind == TY_LONG || b->kind == TY_LONG)
    return ty_long;
  return ty_int;
}

// 노드와 그 아래 모든 노드에 타입을 붙인다.
void add_type(Node *node) {
  if (!node || node->ty)
    return;

  add_type(node->lhs);
  add_type(node->rhs);
  add_type(node->cond);
  add_type(node->then);
  add_type(node->els);
  add_type(node->init);
  add_type(node->inc);
  for (Node *n = node->body; n; n = n->next)
    add_type(n);
  for (Node *n = node->args; n; n = n->next)
    add_type(n);

  switch (node->kind) {
  case ND_NUM:
    node->ty = (node->val == (int)node->val) ? ty_int : ty_long;
    return;
  case ND_ADD:
  case ND_SUB:
  case ND_MUL:
  case ND_DIV:
  case ND_MOD:
    // 포인터 연산은 파서(new_add, new_sub)가 미리 처리해 타입을 붙여 둔다.
    node->ty = common_int(node->lhs->ty, node->rhs->ty);
    return;
  case ND_NEG:
    node->ty = common_int(node->lhs->ty, ty_int);
    return;
  case ND_ASSIGN:
    if (node->lhs->ty->kind == TY_ARRAY)
      error_tok(node->lhs->tok, "배열에는 대입할 수 없다");
    if (node->lhs->ty->kind == TY_STRUCT)
      error_tok(node->lhs->tok, "구조체 대입은 지원하지 않는다");
    node->ty = node->lhs->ty;
    return;
  case ND_EQ:
  case ND_NE:
  case ND_LT:
  case ND_LE:
  case ND_NOT:
  case ND_LOGAND:
  case ND_LOGOR:
    node->ty = ty_int;
    return;
  case ND_FUNCALL:
    node->ty = node->func_ret ? node->func_ret : ty_int;
    return;
  case ND_VAR:
    node->ty = node->var->ty;
    return;
  case ND_MEMBER:
    node->ty = node->member->ty;
    return;
  case ND_ADDR:
    node->ty = pointer_to(node->lhs->ty);   // &배열 은 "배열을 가리키는 포인터"다
    return;
  case ND_DEREF:
    if (!node->lhs->ty->base)
      error_tok(node->tok, "포인터가 아닌 값을 역참조했다");
    node->ty = node->lhs->ty->base;
    return;
  default:
    return;
  }
}
