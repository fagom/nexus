## 1
A TV screen and a phone need different fields. With GraphQL each client names what it wants from one typed schema, instead of the server offering an endpoint per device. It moves the design work into the schema and needs limits on query cost.

## 2
In a federated graph, the gateway splits a query and sends each part to the service that owns those types, then joins the results. Teams release independently. Netflix publishes its Java framework for this as DGS, built on Spring Boot.

## 3
When hundreds of services share a paved path of build plugins, base libraries and framework, a new JDK or security fix can be rolled out by changing the shared parts. The cost is a platform team to maintain it and discipline about not drifting from it.
