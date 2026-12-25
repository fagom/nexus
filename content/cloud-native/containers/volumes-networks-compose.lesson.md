---
title: Data, networks and Compose
level: beginner
minutes: 12
summary: Containers forget everything and know nobody. Volumes give them a memory, networks give them neighbours, and Compose describes it all in one file.
outcomes:
  - Choose between a volume and a bind mount
  - Explain why localhost in a container isn't your computer
  - Describe an app with a database in one Compose file
key_points:
  - What a container writes is gone when it's removed. Data belongs in a volume.
  - In a shared network, containers reach each other by name.
  - localhost inside a container means the container itself.
  - depends_on alone doesn't wait until the database is ready. A health check does.
references:
  - {kind: docs, title: Docker Compose, url: "https://docs.docker.com/compose/", source: Docker docs, minutes: 9, why: "The overview, with links to every setting."}
  - {kind: docs, title: Volumes, url: "https://docs.docker.com/engine/storage/volumes/", source: Docker docs, minutes: 27, why: "Including how to back up a volume."}
  - {kind: docs, title: Networking overview, url: "https://docs.docker.com/engine/network/", source: Docker docs, minutes: 19, why: "What bridge, host and none mean."}
  - {kind: video, title: "Docker networking is CRAZY!! (you NEED to learn it)", url: "https://www.youtube.com/watch?v=bKFMS5C4CG0", source: NetworkChuck, minutes: 39, why: "Every kind of network tried out live. Loud, but thorough."}
interview:
  - q: Your app in a container can't reach the database at localhost:5432, though it runs on the same machine. Why?
    level: beginner
    a: Because a container has its own network, and localhost there means the container itself. If the database is a container too, I put both in the same network and use its name as the host. If it runs directly on the computer, host.docker.internal works with Docker Desktop.
  - q: Would you run the production database in Docker?
    level: intermediate
    a: The container itself isn't the problem, and the speed with a volume is practically the same. What matters is everything around it, such as backups, updates, failover and who gets up at night. Without a team for that, I'd take a managed database. For development and tests, containers are ideal.
---
You start a database in a container, create a few tables and go to lunch. A colleague clears up: `docker rm`. You come back and start it again. Empty.

Nothing's broken. That's how it's meant to work. Containers are supposed to be **replaceable**. So whatever should stay has to live somewhere else.

## Where data can live

:::compare
tabs:
  - label: Volume
    text: |
      ```bash
      docker run -v shop-data:/var/lib/postgresql postgres:18
      ```

      A store with a name, looked after by Docker. It survives the container. **The right one for data.** Check the image's documentation for the path. For Postgres it changed with version 18: before that it was `/var/lib/postgresql/data`.
  - label: Bind mount
    text: |
      ```bash
      docker run -v ./src:/app/src shop-api
      ```

      A folder on your computer, seen in the container. Save in the editor, and it's in there at once. **The right one for developing.** In production you then depend on what's in the folder on that particular server.
  - label: tmpfs
    text: |
      ```bash
      docker run --tmpfs /tmp shop-api
      ```

      In memory only, never on the disk. For temporary files, and for things that aren't to leave traces.
:::

:::note
kind: warning
title: One letter
text: |
  `docker compose down` removes containers and networks. `docker compose down -v` also removes the **volumes**, so your data. No question asked.
:::

## localhost is always me

Each container has its own network, with its own `localhost`. This is the most common puzzle in the first week:

:::slides
title: Who's localhost?
nodes:
  u: client 0,1.6 Your browser
  a: server 4.4,1.6 api | port 8000
  d: db 9.4,1.6 db | port 5432
frames:
  - title: The wrong address
    text: "The API connects to localhost:5432. That's itself. There's no database in there. \"Connection refused\"."
    links: ["a ..> a"]
    hot: [a]
  - title: The right name
    text: "Both are in the same network. Docker runs a small DNS there, so the service's name is its address: db:5432."
    links: ["a ~> d: db:5432"]
  - title: From outside
    text: "Your browser isn't in this network. For it you publish a port: 8080:8000 means that 8080 on your computer leads to 8000 in the container."
    links: ["u ~> a: 8080 to 8000", "a -> d: db:5432"]
  - title: Not everything has to go out
    text: "The database gets no published port. From the outside it doesn't exist, and that's the best firewall."
    links: ["u -> a", "a -> d"]
    hot: [d]
:::

The second typical mistake: the program inside only listens on `127.0.0.1`. Then nobody outside gets to it, even with a published port. It has to listen on `0.0.0.0`.

And careful on a server: `-p 5432:5432` opens the port on **all** network cards, often right past the firewall. `-p 127.0.0.1:5432:5432` keeps it on the machine.

## All of it in one file

```yaml
services:
  api:
    build: .
    ports: ["127.0.0.1:8080:8000"]
    environment:
      DATABASE_URL: postgresql://shop:shop@db:5432/shop
    depends_on:
      db:
        condition: service_healthy

  db:
    image: postgres:18
    environment:
      POSTGRES_USER: shop
      POSTGRES_PASSWORD: shop
    volumes: ["shop-data:/var/lib/postgresql"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U shop"]
      interval: 2s
      retries: 15

volumes:
  shop-data:
```

`docker compose up`, and it's running. A new colleague needs a single command. Compose creates a network for the project by itself, which is why `db` works as a name.

Look at `depends_on`. Without the `condition`, it only waits until the database container has **started**. The database itself takes a few more seconds. Your API is quicker, can't get a connection and gives up. The health check asks: "Are you *ready*?" Even so, a good program tries several times by itself, since a database can go away in the middle of the day as well.

:::order
prompt: "The API can't reach the database. In which order do you check?"
items:
  - "Are both containers running at all? docker compose ps"
  - "What does the database say? docker compose logs db"
  - "Which address is the API using? localhost would be wrong"
  - "Does the name work inside the container? getent hosts db"
  - "Are the user name, password and database right?"
why: From the simple to the special. Most of the time it's the address or the timing.
:::

## Where Compose ends

Compose looks after **one** machine. For developing, for tests in the pipeline and for smaller services on one server it's excellent, and many people run it for years without missing anything.

:::sort
prompt: Compose, or time for something bigger?
buckets: [Compose is enough, Something bigger]
items:
  - {text: "A tool for the team, on one server", into: Compose is enough, why: "Simple, easy to understand, quickly repaired."}
  - {text: "If the server fails, another must take over in seconds", into: Something bigger, why: "Compose knows only this one machine."}
  - {text: "Starting the development environment with five services", into: Compose is enough, why: "What it was made for."}
  - {text: "Updating without a gap, spread over twelve servers", into: Something bigger, why: "That's what orchestrators such as Kubernetes are for."}
:::

:::quiz
questions:
  - q: "In Compose, there are the services web and cache. Under which address does web reach the cache on port 6379?"
    options: ["localhost:6379", "127.0.0.1:6379", "cache:6379", "The IP address of the computer"]
    answer: 3
    why: The service's name is its address in the shared network. localhost would be web itself.
  - q: "You want to change code and see it in the container straight away. What do you use?"
    options: ["A bind mount on the source folder", "A named volume", "A new image for each change", "tmpfs"]
    answer: 1
    why: The folder on your computer and the one in the container are then the same.
:::

:::video
youtube_id: bKFMS5C4CG0
title: "Docker networking is CRAZY!! (you NEED to learn it)"
channel: NetworkChuck
minutes: 39
why: "The first 15 minutes, on bridge networks, are enough for this lesson."
:::

:::think
prompt: |
  Your Compose file contains the database password in plain text, and it's in Git. For the development environment that's fine, says a colleague. When is it, and when does it tip over?
answer: |
  It's fine as long as the password is **worthless**: only for a database on your own computer, with invented data, not reachable from outside. It tips over as soon as one of three things is true: the same password is used somewhere real, the file is also used on a server, or the port is open on the network. In practice, keep the example password in the file, but for the server read it from an environment variable without a default: `${DB_PASSWORD:?missing}`. Then Compose refuses to start rather than running with "shop".
:::
