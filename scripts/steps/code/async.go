package main

import (
	"context"
	"fmt"
	"time"
)

// Go has no async keyword: write blocking code and the runtime parks the goroutine.
func fetch(ctx context.Context, d time.Duration) error {
	select {
	case <-time.After(d):
		return nil
	case <-ctx.Done(): // cancellation is passed down explicitly
		return ctx.Err()
	}
}

func main() {
	ctx := context.Background()
	start := time.Now()
	done := make(chan error)
	for range 100 {
		go func() { done <- fetch(ctx, 50*time.Millisecond) }()
	}
	for range 100 {
		<-done
	}
	fmt.Println("100 concurrent requests in", time.Since(start).Round(10*time.Millisecond))

	short, cancel := context.WithTimeout(ctx, 100*time.Millisecond)
	defer cancel()
	fmt.Println("slow call:", fetch(short, 5*time.Second))
}
