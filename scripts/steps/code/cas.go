package main

import (
	"fmt"
	"sync"
	"sync/atomic"
)

type node struct {
	value int
	next  *node
}

// Stack is a Treiber stack: push and pop swing the head pointer with compare-and-swap.
type Stack struct{ head atomic.Pointer[node] }

func (s *Stack) Push(v int) {
	n := &node{value: v}
	for {
		n.next = s.head.Load()
		if s.head.CompareAndSwap(n.next, n) {
			return
		}
	}
}

func (s *Stack) Pop() (int, bool) {
	for {
		h := s.head.Load()
		if h == nil {
			return 0, false
		}
		if s.head.CompareAndSwap(h, h.next) {
			return h.value, true
		}
	}
}

func main() {
	var s Stack
	var wg sync.WaitGroup
	for i := range 1000 {
		wg.Add(1)
		go func() { defer wg.Done(); s.Push(i) }()
	}
	wg.Wait()
	sum, count := 0, 0
	for v, ok := s.Pop(); ok; v, ok = s.Pop() {
		sum, count = sum+v, count+1
	}
	fmt.Println(count, "items popped, sum", sum)
}
