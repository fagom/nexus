package main

import (
	"fmt"
	"sync"
)

func main() {
	jobs := make(chan int, 4) // bounded
	results := make(chan int)
	go func() {
		defer close(jobs) // the sender closes: consumers' range loops then end
		for i := range 20 {
			jobs <- i
		}
	}()
	var wg sync.WaitGroup
	for range 3 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := range jobs {
				results <- j * j
			}
		}()
	}
	go func() { wg.Wait(); close(results) }()
	count, sum := 0, 0
	for r := range results {
		count, sum = count+1, sum+r
	}
	fmt.Println(count, "results, sum", sum)
}
