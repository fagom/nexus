## 1
You cannot upgrade what you have not listed. Build an inventory of every application, its Java version, main libraries and owner, taken from build files and running processes. The long tail of unowned services usually takes longer than the technical changes.

## 2
Start with a few services that stress the runtime: big heaps, heavy traffic, unusual libraries. Problems in collectors, reflection or native code appear there, and fixes go into shared libraries before hundreds of teams hit them. Keep the ability to roll back.

## 3
Recipe tools such as OpenRewrite change build files and deprecated calls across repositories and open pull requests. Then canary each service and compare error rate, latency, CPU and memory with the old version. Automate the approval where the numbers are clear.
