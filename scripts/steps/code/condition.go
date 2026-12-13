package main

import (
	"fmt"
	"sync"
)

type Latch struct {
	mu    sync.Mutex
	cond  *sync.Cond
	count int
}

func NewLatch(n int) *Latch {
	l := &Latch{count: n}
	l.cond = sync.NewCond(&l.mu)
	return l
}

func (l *Latch) Done() {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.count--
	if l.count == 0 {
		l.cond.Broadcast()
	}
}

func (l *Latch) Wait() {
	l.mu.Lock()
	defer l.mu.Unlock()
	for l.count > 0 {
		l.cond.Wait() // unlocks while asleep, locks again on waking
	}
}

func main() {
	latch := NewLatch(3)
	done := make(chan struct{})
	go func() {
		latch.Wait()
		fmt.Println("all ready, starting")
		close(done)
	}()
	for i := range 3 {
		go func() {
			fmt.Println("worker", i, "ready")
			latch.Done()
		}()
	}
	<-done
}
