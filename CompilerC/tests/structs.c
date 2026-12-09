int printf(char *fmt, ...);

struct Point {
  int x;
  int y;
};

struct Mixed {
  char c;
  long l;
  char d;
  int i;
};

struct Node {
  int value;
  struct Node *next;
};

int dist2(struct Point *a, struct Point *b) {
  int dx = a->x - b->x;
  int dy = a->y - b->y;
  return dx * dx + dy * dy;
}

int main() {
  struct Point p;
  struct Point q;
  p.x = 1;
  p.y = 2;
  q.x = 4;
  q.y = 6;
  printf("dist2 = %d\n", dist2(&p, &q));

  struct Mixed m;
  printf("sizeof Point=%ld Mixed=%ld Node=%ld\n", sizeof(struct Point), sizeof(m), sizeof(struct Node));
  printf("offset c=%ld l=%ld d=%ld i=%ld\n", (char *)&m.c - (char *)&m, (char *)&m.l - (char *)&m,
         (char *)&m.d - (char *)&m, (char *)&m.i - (char *)&m);

  struct Node nodes[5];
  for (int i = 0; i < 5; i = i + 1) {
    nodes[i].value = i * i;
    if (i < 4)
      nodes[i].next = &nodes[i + 1];
    else
      nodes[i].next = 0;
  }
  int sum = 0;
  for (struct Node *n = &nodes[0]; n; n = n->next)
    sum = sum + n->value;
  printf("list sum = %d\n", sum);
  return 0;
}
