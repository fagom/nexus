package main

import (
	"errors"
	"fmt"
	"sync"
	"time"
)

func fetch(i int) (int, error) {
	time.Sleep(50 * time.Millisecond)
	if i == 7 {
		return 0, errors.New("bad record 7")
	}
	return i * 10, nil
}

func main() {
	start := time.Now()
	jobs := make(chan int)
	var (
		mu       sync.Mutex
		wg       sync.WaitGroup
		total    int
		failures []error
	)
	for range 5 { // five workers, however many jobs
		wg.Add(1)
		go func() {
			defer wg.Done()
			for i := range jobs {
				v, err := fetch(i)
				mu.Lock()
				if err != nil {
					failures = append(failures, err)
				} else {
					total += v
				}
				mu.Unlock()
			}
		}()
	}
	for i := range 20 {
		jobs <- i
	}
	close(jobs)
	wg.Wait()
	fmt.Println("total", total, "failures", failures, "in", time.Since(start).Round(10*time.Millisecond))
}
