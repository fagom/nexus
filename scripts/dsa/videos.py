"""Videos per DSA lesson. Add one only after `nexus.cli verify-videos -v` shows the same title."""

_NC = "NeetCode"


def _v(vid, title, channel=_NC):
    return {"youtube_id": vid, "title": title, "channel": channel}


VIDEOS = {
    "big-o": [_v("HtSuA80QTyo", "Lecture 1: Algorithmic Thinking, Peak Finding", "MIT OpenCourseWare")],
    "hash-maps": [_v("KLlXCFG5TnA", "Two Sum - Leetcode 1 - HashMap - Python")],
    "frequency-grouping": [_v("vzdNOK2oB2E", "Group Anagrams - Categorize Strings by Count - Leetcode 49"),
                           _v("9UtInBqnCgA", "Valid Anagram - Leetcode 242 - Python")],
    "opposite-ends": [_v("UuiTKBwPgAo", "Container with Most Water - Leetcode 11 - Python")],
    "k-sum": [_v("jzZsG8n2R9A", "3Sum - Leetcode 15 - Python")],
    "variable-window": [_v("wiGpQwVHdE0", "Longest Substring Without Repeating Characters - Leetcode 3 - Python"),
                        _v("1pkOgXD63yU", "Sliding Window: Best Time to Buy and Sell Stock - Leetcode 121 - Python")],
    "window-counts": [_v("jSto0O4AJbM", "Minimum Window Substring - Airbnb Interview Question - Leetcode 76")],
    "stacks": [_v("WTzjTskDFMg", "Valid Parentheses - Stack - Leetcode 20 - Python")],
    "monotonic-stack": [_v("cTBiBSnjO3c", "Daily Temperatures - Monotonic Stack - Leetcode 739 - Python")],
    "bounds": [_v("s4DPM8ct1pI", "Binary Search - Leetcode 704 - Python")],
    "rotated-arrays": [_v("U8XENwh8Oy8", "Search in rotated sorted array - Leetcode 33 - Python")],
    "search-on-answer": [_v("U2SozAs9RzA", "Koko Eating Bananas - Binary Search - Leetcode 875 - Python")],
    "reversal": [_v("G0_I-ZF0S38", "Reverse Linked List - Iterative AND Recursive - Leetcode 206 - Python")],
    "fast-slow": [_v("gBTe7lFR3vc", "Linked List Cycle - Floyd's Tortoise and Hare - Leetcode 141 - Python")],
    "merging": [_v("XIdigk956u0", "Merge Two Sorted Lists - Leetcode 21 - Python")],
    "traversals": [_v("OnSn2XEQ4MY", "Invert Binary Tree - Depth First Search - Leetcode 226")],
    "level-order": [_v("6ZnyEApgFYg", "Binary Tree Level Order Traversal - BFS - Leetcode 102")],
    "bst": [_v("s6ATEkipzow", "Validate Binary Search Tree - Depth First Search - Leetcode 98")],
    "two-heaps": [_v("itmhHWaHupI", "Find Median from Data Stream - Heap & Priority Queue - Leetcode 295")],
    "bfs-dfs": [_v("pV2kpPD66nE", "NUMBER OF ISLANDS - Leetcode 200 - Python")],
    "topological-sort": [_v("EgI5nU9etnU", "Course Schedule - Graph Adjacency List - Leetcode 207")],
    "union-find": [_v("FXWRE67PLL0", "Redundant Connection - Union Find - Leetcode 684 - Python")],
    "dijkstra": [_v("EaphyqKU4PQ", "Network Delay Time - Dijkstra's algorithm - Leetcode 743")],
    "subsets": [_v("REOH22Xwdkk", "Subsets - Backtracking - Leetcode 78"),
                _v("GBKI9VSKdGg", "Combination Sum - Backtracking - Leetcode 39 - Python")],
    "constraint-search": [_v("Ph95IHmRp5M", "N-Queens - Backtracking - Leetcode 51 - Python")],
    "dp-intro": [_v("73r3KWiEvyk", "House Robber -  Leetcode 198 - Python Dynamic Programming")],
    "knapsack": [_v("H9bfqozjoqs", "Coin Change - Dynamic Programming Bottom Up - Leetcode 322")],
    "two-sequence-dp": [_v("XYi2-LPrwm4", "Edit Distance - Dynamic Programming - Leetcode 72 - Python")],
    "lis": [_v("cjWnW0hdF1Y", "Longest Increasing Subsequence - Dynamic Programming - Leetcode 300")],
    "greedy": [_v("Yan0cv2cLy8", "Jump Game - Greedy - Leetcode 55")],
    "merge-intervals": [_v("44H3cEC2fFM", "Merge Intervals - Sorting - Leetcode 56")],
    "tries": [_v("oobqoCJlHA0", "Implement Trie (Prefix Tree) - Leetcode 208")],
}
