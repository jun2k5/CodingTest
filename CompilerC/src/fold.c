#include "mycc.h"

// 상수 접기: 피연산자가 모두 정수 상수인 식을 컴파일할 때 미리 계산한다.
// 결과는 노드 타입(int면 32비트, long이면 64비트)에 맞춰 자른다.

int fold_count;

static long wrap(long v, Type *ty) {
  if (ty && ty->kind == TY_INT)
    return (int)(unsigned int)(unsigned long)v;   // 32비트로 자르고 부호 확장(gcc 동작)
  return v;
}

static Node *num_like(Node *orig, long val) {
  Node *n = calloc(1, sizeof(Node));
  n->kind = ND_NUM;
  n->tok = orig->tok;
  n->ty = orig->ty;
  n->val = wrap(val, orig->ty);
  fold_count++;
  return n;
}

static bool is_num(Node *n) {
  return n && n->kind == ND_NUM;
}

Node *fold(Node *node) {
  if (!node)
    return NULL;
  node->lhs = fold(node->lhs);
  node->rhs = fold(node->rhs);
  node->cond = fold(node->cond);
  node->then = fold(node->then);
  node->els = fold(node->els);
  node->init = fold(node->init);
  node->inc = fold(node->inc);
  Node **pp = &node->body;
  for (Node *n = node->body; n; n = n->next) {
    Node *next = n->next;
    *pp = fold(n);
    (*pp)->next = next;
    pp = &(*pp)->next;
  }
  pp = &node->args;
  for (Node *n = node->args; n; n = n->next) {
    Node *next = n->next;
    *pp = fold(n);
    (*pp)->next = next;
    pp = &(*pp)->next;
  }

  // 포인터 연산 결과는 접지 않는다(피연산자 중 하나가 주소라 상수가 될 일도 없다).
  if (node->ty && !is_integer(node->ty))
    return node;

  Node *l = node->lhs, *r = node->rhs;
  switch (node->kind) {
  case ND_ADD: if (is_num(l) && is_num(r)) return num_like(node, (long)((unsigned long)l->val + (unsigned long)r->val)); break;
  case ND_SUB: if (is_num(l) && is_num(r)) return num_like(node, (long)((unsigned long)l->val - (unsigned long)r->val)); break;
  case ND_MUL: if (is_num(l) && is_num(r)) return num_like(node, (long)((unsigned long)l->val * (unsigned long)r->val)); break;
  case ND_DIV:
    // 0으로 나누기와 LONG_MIN / -1은 실행 시 동작(예외)을 바꾸지 않도록 접지 않는다.
    if (is_num(l) && is_num(r) && r->val != 0 && !(r->val == -1 && l->val == (long)(1UL << 63)))
      return num_like(node, l->val / r->val);
    break;
  case ND_MOD:
    if (is_num(l) && is_num(r) && r->val != 0 && !(r->val == -1 && l->val == (long)(1UL << 63)))
      return num_like(node, l->val % r->val);
    break;
  case ND_NEG: if (is_num(l)) return num_like(node, (long)(0UL - (unsigned long)l->val)); break;
  case ND_NOT: if (is_num(l)) return num_like(node, !l->val); break;
  case ND_EQ:  if (is_num(l) && is_num(r)) return num_like(node, l->val == r->val); break;
  case ND_NE:  if (is_num(l) && is_num(r)) return num_like(node, l->val != r->val); break;
  case ND_LT:  if (is_num(l) && is_num(r)) return num_like(node, l->val < r->val); break;
  case ND_LE:  if (is_num(l) && is_num(r)) return num_like(node, l->val <= r->val); break;
  case ND_LOGAND:
    if (is_num(l) && !l->val) return num_like(node, 0);          // 0 && x → 0 (x는 실행되지 않는다)
    if (is_num(l) && is_num(r)) return num_like(node, r->val != 0);
    break;
  case ND_LOGOR:
    if (is_num(l) && l->val) return num_like(node, 1);           // 1 || x → 1
    if (is_num(l) && is_num(r)) return num_like(node, r->val != 0);
    break;
  case ND_CAST:
    if (is_num(l)) {
      long v = l->val;
      if (node->ty->kind == TY_CHAR)
        v = (char)v;
      return num_like(node, v);
    }
    break;
  case ND_IF:
    // if (상수) 는 한쪽 가지만 남긴다.
    if (is_num(node->cond)) {
      fold_count++;
      if (node->cond->val)
        return node->then;
      if (node->els)
        return node->els;
      Node *empty = calloc(1, sizeof(Node));
      empty->kind = ND_BLOCK;
      empty->tok = node->tok;
      return empty;
    }
    break;
  default:
    break;
  }
  return node;
}
