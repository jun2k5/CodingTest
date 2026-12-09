#include "mycc.h"

// 스택 머신 방식 코드 생성. 식의 값은 항상 rax에 남긴다.
// 이항 연산은 오른쪽을 계산해 push하고, 왼쪽을 계산한 뒤 pop rdi로 꺼내 계산한다.

static FILE *out;
static int depth;            // push한 횟수 - pop한 횟수. 호출 전 16바이트 정렬에 쓴다.
static Obj *current_fn;
static char *argreg8[] = {"dil", "sil", "dl", "cl", "r8b", "r9b"};
static char *argreg32[] = {"edi", "esi", "edx", "ecx", "r8d", "r9d"};
static char *argreg64[] = {"rdi", "rsi", "rdx", "rcx", "r8", "r9"};

static void gen_expr(Node *node);
static void gen_stmt(Node *node);

static void println(char *fmt, ...) {
  va_list ap;
  va_start(ap, fmt);
  vfprintf(out, fmt, ap);
  va_end(ap);
  fprintf(out, "\n");
}

static int count(void) {
  static int i = 1;
  return i++;
}

static void push(void) {
  println("  push rax");
  depth++;
}

static void pop(char *reg) {
  println("  pop %s", reg);
  depth--;
}

// 노드가 가리키는 메모리 주소를 rax에 넣는다. 주소가 없는 식(1 + 2 등)이면 오류다.
static void gen_addr(Node *node) {
  switch (node->kind) {
  case ND_VAR:
    if (node->var->is_local)
      println("  lea rax, [rbp - %d]", node->var->offset);
    else
      println("  lea rax, [rip + %s]", node->var->name);   // 위치 독립 코드(PIE)용 RIP 상대 주소
    return;
  case ND_DEREF:
    gen_expr(node->lhs);
    return;
  case ND_MEMBER:
    gen_addr(node->lhs);
    println("  add rax, %d", node->member->offset);
    return;
  default:
    error_tok(node->tok, "대입할 수 있는 값(lvalue)이 아니다");
  }
}

// rax에 든 주소에서 값을 읽는다. 크기가 작으면 부호를 늘려 64비트로 만든다.
static void load(Type *ty) {
  if (ty->kind == TY_ARRAY || ty->kind == TY_STRUCT)
    return;   // 배열·구조체는 주소 자체가 값이다(배열은 첫 원소 포인터로 바뀐다)
  if (ty->size == 1)
    println("  movsx rax, BYTE PTR [rax]");
  else if (ty->size == 4)
    println("  movsxd rax, DWORD PTR [rax]");
  else
    println("  mov rax, QWORD PTR [rax]");
}

// 스택 맨 위의 주소에 rax 값을 쓴다.
static void store(Type *ty) {
  pop("rdi");
  if (ty->size == 1)
    println("  mov BYTE PTR [rdi], al");
  else if (ty->size == 4)
    println("  mov DWORD PTR [rdi], eax");
  else
    println("  mov QWORD PTR [rdi], rax");
}

static void sign_extend_result(Type *ty) {
  if (ty->kind == TY_INT)
    println("  movsxd rax, eax");    // int 연산 결과를 32비트로 자른다
  else if (ty->kind == TY_CHAR)
    println("  movsx rax, al");
}

static void gen_expr(Node *node) {
  switch (node->kind) {
  case ND_NUM:
    println("  mov rax, %ld", node->val);
    return;
  case ND_NEG:
    gen_expr(node->lhs);
    println("  neg rax");
    sign_extend_result(node->ty);
    return;
  case ND_VAR:
  case ND_MEMBER:
    gen_addr(node);
    load(node->ty);
    return;
  case ND_DEREF:
    gen_expr(node->lhs);
    load(node->ty);
    return;
  case ND_ADDR:
    gen_addr(node->lhs);
    return;
  case ND_CAST:
    gen_expr(node->lhs);
    sign_extend_result(node->ty);   // long·포인터로 바꿀 때는 할 일이 없다
    return;
  case ND_ASSIGN:
    gen_addr(node->lhs);
    push();
    gen_expr(node->rhs);
    store(node->ty);
    return;
  case ND_NOT:
    gen_expr(node->lhs);
    println("  cmp rax, 0");
    println("  sete al");
    println("  movzx rax, al");
    return;
  case ND_LOGAND: {
    int c = count();
    gen_expr(node->lhs);
    println("  cmp rax, 0");
    println("  je .L.false.%d", c);
    gen_expr(node->rhs);
    println("  cmp rax, 0");
    println("  je .L.false.%d", c);
    println("  mov rax, 1");
    println("  jmp .L.end.%d", c);
    println(".L.false.%d:", c);
    println("  mov rax, 0");
    println(".L.end.%d:", c);
    return;
  }
  case ND_LOGOR: {
    int c = count();
    gen_expr(node->lhs);
    println("  cmp rax, 0");
    println("  jne .L.true.%d", c);
    gen_expr(node->rhs);
    println("  cmp rax, 0");
    println("  jne .L.true.%d", c);
    println("  mov rax, 0");
    println("  jmp .L.end.%d", c);
    println(".L.true.%d:", c);
    println("  mov rax, 1");
    println(".L.end.%d:", c);
    return;
  }
  case ND_FUNCALL: {
    int nargs = 0;
    for (Node *arg = node->args; arg; arg = arg->next) {
      gen_expr(arg);
      push();
      nargs++;
    }
    for (int i = nargs - 1; i >= 0; i--)
      pop(argreg64[i]);
    // call 직전에 rsp가 16의 배수여야 한다(System V ABI). push가 홀수 번 남았으면 8바이트 맞춘다.
    bool pad = depth % 2 == 1;
    if (pad)
      println("  sub rsp, 8");
    println("  mov eax, 0");       // 가변 인자 함수용: 벡터 레지스터로 넘긴 인자 수
    println("  call %s", node->funcname);
    if (pad)
      println("  add rsp, 8");
    sign_extend_result(node->ty);  // char/int를 돌려주는 함수는 rax 위쪽을 보장하지 않는다
    return;
  }
  default:
    break;
  }

  gen_expr(node->rhs);
  push();
  gen_expr(node->lhs);
  pop("rdi");

  switch (node->kind) {
  case ND_ADD:
    println("  add rax, rdi");
    sign_extend_result(node->ty);
    return;
  case ND_SUB:
    println("  sub rax, rdi");
    sign_extend_result(node->ty);
    return;
  case ND_MUL:
    println("  imul rax, rdi");
    sign_extend_result(node->ty);
    return;
  case ND_DIV:
  case ND_MOD:
    println("  cqo");                // rax의 부호를 rdx로 늘린다(rdx:rax)
    println("  idiv rdi");           // 몫은 rax, 나머지는 rdx
    if (node->kind == ND_MOD)
      println("  mov rax, rdx");
    sign_extend_result(node->ty);
    return;
  case ND_EQ:
  case ND_NE:
  case ND_LT:
  case ND_LE:
    println("  cmp rax, rdi");
    if (node->kind == ND_EQ)
      println("  sete al");
    else if (node->kind == ND_NE)
      println("  setne al");
    else if (node->kind == ND_LT)
      println("  setl al");
    else
      println("  setle al");
    println("  movzx rax, al");
    return;
  default:
    error_tok(node->tok, "코드를 만들 수 없는 식");
  }
}

static void gen_stmt(Node *node) {
  switch (node->kind) {
  case ND_IF: {
    int c = count();
    gen_expr(node->cond);
    println("  cmp rax, 0");
    println("  je .L.else.%d", c);
    gen_stmt(node->then);
    println("  jmp .L.end.%d", c);
    println(".L.else.%d:", c);
    if (node->els)
      gen_stmt(node->els);
    println(".L.end.%d:", c);
    return;
  }
  case ND_FOR: {
    int c = count();
    node->label = c;
    if (node->init)
      gen_stmt(node->init);
    println(".L.begin.%d:", c);
    if (node->cond) {
      gen_expr(node->cond);
      println("  cmp rax, 0");
      println("  je .L.end.%d", c);
    }
    gen_stmt(node->then);
    println(".L.continue.%d:", c);   // continue는 증감식 바로 앞으로 간다
    if (node->inc)
      gen_expr(node->inc);
    println("  jmp .L.begin.%d", c);
    println(".L.end.%d:", c);
    return;
  }
  case ND_BLOCK:
    for (Node *n = node->body; n; n = n->next)
      gen_stmt(n);
    return;
  case ND_RETURN:
    gen_expr(node->lhs);
    println("  jmp .L.return.%s", current_fn->name);
    return;
  case ND_EXPR_STMT:
    gen_expr(node->lhs);
    return;
  case ND_BREAK:
    println("  jmp .L.end.%d", node->target->label);
    return;
  case ND_CONTINUE:
    println("  jmp .L.continue.%d", node->target->label);
    return;
  default:
    error_tok(node->tok, "코드를 만들 수 없는 문장");
  }
}

// 지역 변수마다 rbp 아래 위치를 정한다. 각자 정렬에 맞추고 전체는 16의 배수로 맞춘다.
static void assign_lvar_offsets(Obj *prog) {
  for (Obj *fn = prog; fn; fn = fn->next) {
    if (!fn->is_function)
      continue;
    int offset = 0;
    for (Obj *var = fn->locals; var; var = var->next) {
      offset += var->ty->size;
      offset = align_to(offset, var->ty->align);
      var->offset = offset;
    }
    fn->stack_size = align_to(offset, 16);
  }
}

static void store_param(int r, int offset, int size) {
  if (size == 1)
    println("  mov BYTE PTR [rbp - %d], %s", offset, argreg8[r]);
  else if (size == 4)
    println("  mov DWORD PTR [rbp - %d], %s", offset, argreg32[r]);
  else
    println("  mov QWORD PTR [rbp - %d], %s", offset, argreg64[r]);
}

static void emit_data(Obj *prog) {
  for (Obj *var = prog; var; var = var->next) {
    if (var->is_function)
      continue;
    bool is_static = strncmp(var->name, ".L", 2) == 0;
    if (!is_static)
      println("  .globl %s", var->name);
    println("  .data");
    println("  .align %d", var->ty->align);
    println("%s:", var->name);
    if (var->init_data) {
      for (int i = 0; i < var->ty->size; i++)
        println("  .byte %d", var->init_data[i]);
    } else if (var->has_init_val) {
      char *dir = var->ty->size == 1 ? ".byte" : var->ty->size == 4 ? ".long" : ".quad";
      println("  %s %ld", dir, var->init_val);
    } else {
      println("  .zero %d", var->ty->size);
    }
  }
}

static void emit_text(Obj *prog) {
  for (Obj *fn = prog; fn; fn = fn->next) {
    if (!fn->is_function || !fn->is_definition)
      continue;
    println("  .globl %s", fn->name);
    println("  .text");
    println("%s:", fn->name);
    current_fn = fn;

    // 프롤로그: 이전 rbp를 저장하고 지역 변수 공간을 잡는다.
    println("  push rbp");
    println("  mov rbp, rsp");
    if (fn->stack_size)
      println("  sub rsp, %d", fn->stack_size);

    int i = 0;
    for (Obj *var = fn->params; var && i < 6; var = var->next) {
      // fn->params는 locals 목록의 앞부분이다. 매개변수 수만큼만 레지스터에서 옮긴다.
      int nparams = 0;
      for (Type *t = fn->ty->params; t; t = t->next)
        nparams++;
      if (i >= nparams)
        break;
      store_param(i++, var->offset, var->ty->size);
    }

    gen_stmt(fn->body);
    if (depth != 0)
      error("내부 오류: push/pop 짝이 맞지 않는다(%d)", depth);
    println("  mov rax, 0");   // return 없이 끝나면 0(main의 C99 규칙과 같다)

    // 에필로그
    println(".L.return.%s:", fn->name);
    println("  mov rsp, rbp");
    println("  pop rbp");
    println("  ret");
  }
}

void codegen(Obj *prog, FILE *o) {
  out = o;
  println("  .intel_syntax noprefix");
  assign_lvar_offsets(prog);
  emit_data(prog);
  emit_text(prog);
  println("  .section .note.GNU-stack,\"\",@progbits");
}
