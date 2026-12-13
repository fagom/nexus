package main

import (
	"fmt"
	"runtime"
	"sync"
	"sync/atomic"
)

func main() {
	var plain int
	var safe atomic.Int64
	var wg sync.WaitGroup
	for range 8 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for range 1000 {
				seen := plain // read
				runtime.Gosched()
				plain = seen + 1 // write: a data race, on purpose
				safe.Add(1)      // one indivisible step
			}
		}()
	}
	wg.Wait()
	fmt.Println("plain: ", plain, "of 8000 (updates were lost)")
	fmt.Println("atomic:", safe.Load(), "of 8000")
}
