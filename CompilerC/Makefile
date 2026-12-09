CFLAGS=-std=c11 -g -Wall -Wextra -Wno-unused-parameter
SRCS=$(wildcard src/*.c)
OBJS=$(SRCS:.c=.o)

mycc: $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^

$(OBJS): src/mycc.h

test: mycc
	./test.sh
	MYCC_FLAGS=-fno-fold ./test.sh
	./run_c_tests.sh

clean:
	rm -f mycc src/*.o tmp* tests/*.s tests/*.exe

.PHONY: test clean
