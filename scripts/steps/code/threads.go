package main

import (
	"fmt"
	"runtime"
	"sync"
	"time"
)

func main() {
	start := time.Now()
	var wg sync.WaitGroup
	results := make([]string, 1000)
	for i := range results {
		wg.Add(1)
		go func() { // a goroutine costs a few KB, not a whole OS thread stack
			defer wg.Done()
			time.Sleep(200 * time.Millisecond)
			results[i] = fmt.Sprintf("job%d", i) // each writes its own slot: no lock needed
		}()
	}
	fmt.Println("goroutines alive:", runtime.NumGoroutine())
	wg.Wait()
	fmt.Println(len(results), "jobs done in", time.Since(start).Round(100*time.Millisecond))
}
