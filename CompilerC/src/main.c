#include "mycc.h"

static char *opt_o;
static char *input_path;
static bool opt_fold = true;
static bool opt_tokens;
static bool opt_ast;

static void usage(int status) {
  fprintf(stderr, "사용법: mycc [-o 출력.s] [-fno-fold] [--tokens] [--ast] 입력.c\n");
  exit(status);
}

static void parse_args(int argc, char **argv) {
  for (int i = 1; i < argc; i++) {
    if (!strcmp(argv[i], "--help"))
      usage(0);
    if (!strcmp(argv[i], "-o")) {
      if (!argv[++i])
        usage(1);
      opt_o = argv[i];
      continue;
    }
    if (!strcmp(argv[i], "-fno-fold")) {
      opt_fold = false;
      continue;
    }
    if (!strcmp(argv[i], "--tokens")) {
      opt_tokens = true;
      continue;
    }
    if (!strcmp(argv[i], "--ast")) {
      opt_ast = true;
      continue;
    }
    if (argv[i][0] == '-' && argv[i][1] != '\0')
      error("알 수 없는 옵션: %s", argv[i]);
    input_path = argv[i];
  }
  if (!input_path)
    usage(1);
}

static void dump_tokens(Token *tok) {
  static char *kinds[] = {"IDENT", "PUNCT", "KEYWORD", "NUM", "STR", "EOF"};
  for (; tok; tok = tok->next)
    printf("%d\t%-8s %.*s\n", tok->line, kinds[tok->kind], tok->len, tok->loc);
}

static char *type_name_of(Type *ty, char *buf) {
  switch (ty->kind) {
  case TY_CHAR: return strcpy(buf, "char");
  case TY_INT: return strcpy(buf, "int");
  case TY_LONG: return strcpy(buf, "long");
  case TY_PTR: {
    char inner[64];
    sprintf(buf, "%s*", type_name_of(ty->base, inner));
    return buf;
  }
  case TY_ARRAY: {
    char inner[64];
    sprintf(buf, "%s[%d]", type_name_of(ty->base, inner), ty->array_len);
    return buf;
  }
  case TY_STRUCT:
    sprintf(buf, "struct(%d)", ty->size);
    return buf;
  }
  return strcpy(buf, "?");
}

static void dump_node(Node *n, int indent) {
  static char *names[] = {"+", "-", "*", "/", "%", "neg", "==", "!=", "<", "<=", "=", "addr",
                          "deref", "!", "&&", "||", "member", "return", "if", "for", "block",
                          "call", "expr", "var", "num", "cast", "break", "continue"};
  char tb[128];
  if (!n)
    return;
  printf("%*s%s", indent * 2, "", names[n->kind]);
  if (n->kind == ND_NUM)
    printf(" %ld", n->val);
  if (n->kind == ND_VAR)
    printf(" %s", n->var->name[0] == '.' ? "\"문자열\"" : n->var->name);
  if (n->kind == ND_FUNCALL)
    printf(" %s", n->funcname);
  if (n->kind == ND_MEMBER)
    printf(" +%d", n->member->offset);
  if (n->ty)
    printf("  : %s", type_name_of(n->ty, tb));
  printf("\n");
  dump_node(n->init, indent + 1);
  dump_node(n->cond, indent + 1);
  dump_node(n->lhs, indent + 1);
  dump_node(n->rhs, indent + 1);
  dump_node(n->then, indent + 1);
  dump_node(n->els, indent + 1);
  dump_node(n->inc, indent + 1);
  for (Node *b = n->body; b; b = b->next)
    dump_node(b, indent + 1);
  for (Node *a = n->args; a; a = a->next)
    dump_node(a, indent + 1);
}

int main(int argc, char **argv) {
  parse_args(argc, argv);
  Token *tok = tokenize_file(input_path);
  if (opt_tokens) {
    dump_tokens(tok);
    return 0;
  }
  Obj *prog = parse(tok);
  for (Obj *fn = prog; fn; fn = fn->next) {
    if (fn->is_function && fn->is_definition) {
      add_type(fn->body);
      if (opt_fold)
        fn->body = fold(fn->body);
    }
  }
  if (opt_ast) {
    for (Obj *fn = prog; fn; fn = fn->next)
      if (fn->is_function && fn->is_definition) {
        printf("function %s\n", fn->name);
        dump_node(fn->body, 1);
      }
    if (opt_fold)
      printf("접은 노드: %d\n", fold_count);
    return 0;
  }
  FILE *out = opt_o ? fopen(opt_o, "w") : stdout;
  if (!out)
    error("%s를 쓸 수 없다", opt_o);
  codegen(prog, out);
  return 0;
}
