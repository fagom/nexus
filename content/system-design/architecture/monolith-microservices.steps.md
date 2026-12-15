## 1
With a team of ten, one repository, one deploy and one database let a feature ship in a day. A bug anywhere can take everything down, which is acceptable while the system is small.

## 2
A burst of invoice exports uses all CPU and checkout slows. Scaling the whole application to fix one hot function wastes money, and thirty engineers queue behind one release train.

## 3
A gateway sends `/search` to the new service and everything else to the old application. Start at 1% of traffic, compare results and raise it. If it goes wrong, switch the route back.

## 4
The request writes a job and returns in milliseconds; workers scaled separately produce the file. The user sees “preparing” and gets a link. A queue failure delays exports without breaking the site.

## 5
A call that used to be a function can now time out, so it needs deadlines, retries and a fallback. A report joining orders and search data needs an events pipeline. Budget for that before splitting.
