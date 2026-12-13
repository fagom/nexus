package main

import (
	"fmt"
	"sync"
)

type Account struct {
	id, balance int
	mu          sync.Mutex
}

func transfer(a, b *Account, amount int) {
	first, second := a, b
	if first.id > second.id {
		first, second = second, first // always lock the lower id first
	}
	first.mu.Lock()
	defer first.mu.Unlock()
	second.mu.Lock()
	defer second.mu.Unlock()
	a.balance -= amount
	b.balance += amount
}

func main() {
	x, y := &Account{id: 1, balance: 1000}, &Account{id: 2, balance: 1000}
	var wg sync.WaitGroup
	for i := range 6 {
		src, dst := x, y
		if i%2 == 1 {
			src, dst = y, x
		}
		wg.Add(1)
		go func() {
			defer wg.Done()
			for range 500 {
				transfer(src, dst, 1)
			}
		}()
	}
	wg.Wait()
	fmt.Println("balances:", x.balance, y.balance, "total", x.balance+y.balance)
	fmt.Println("TryLock on a free lock:", x.mu.TryLock())
}
