package main

import (
	"fmt"
	"sync"
)

type Account struct {
	mu      sync.Mutex // guards balance
	balance int
}

func (a *Account) Withdraw(amount int) bool {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.withdrawLocked(amount)
}

// Go's mutex is not reentrant, so shared logic goes in a helper that assumes the lock is held.
func (a *Account) withdrawLocked(amount int) bool {
	if amount > a.balance {
		return false
	}
	a.balance -= amount
	return true
}

func main() {
	a := &Account{balance: 100}
	var wg sync.WaitGroup
	for range 10 {
		wg.Add(1)
		go func() { defer wg.Done(); a.Withdraw(30) }()
	}
	wg.Wait()
	fmt.Println("balance after ten withdrawals of 30:", a.balance)
}
