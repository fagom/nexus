package main

import (
	"fmt"
	"sync"
	"time"
)

func main() {
	permits := make(chan struct{}, 3) // a buffered channel is a counting semaphore
	var (
		mu           sync.Mutex
		wg           sync.WaitGroup
		active, peak int
	)
	for range 5 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for range 3 {
				permits <- struct{}{}
				mu.Lock()
				active++
				peak = max(peak, active)
				mu.Unlock()
				time.Sleep(20 * time.Millisecond)
				mu.Lock()
				active--
				mu.Unlock()
				<-permits
			}
		}()
	}
	wg.Wait()
	fmt.Println("peak concurrent queries:", peak)
}
