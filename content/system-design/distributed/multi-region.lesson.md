---
title: Several regions
level: staff
minutes: 16
summary: The same service on three continents. The computers are the easy part. The hard part is who's allowed to write, and what happens when a continent falls silent.
outcomes:
  - Give the three reasons for a second region, and tell which one you have
  - Choose where writes go, and name the price
  - Plan the evacuation of a region
key_points:
  - Closer users, more safety, or the law. Each reason leads to a different design.
  - "Usually the best compromise: every user has a home region where their data is written."
  - Between regions, each agreement costs 60 to 200 milliseconds. Physics doesn't negotiate.
  - A second region only helps if it has room for everybody and doesn't secretly depend on the first.
references:
  - {kind: article, title: Static stability using Availability Zones, url: "https://aws.amazon.com/builders-library/static-stability-using-availability-zones/", source: Amazon Builders' Library, minutes: 20, why: "Why nothing new should have to be started in an emergency. It applies to regions as well."}
  - {kind: article, title: Summary of the Amazon DynamoDB service disruption, url: "https://aws.amazon.com/message/101925/", source: AWS, minutes: 15, why: "Shows how far a regional fault reaches, and which services others silently depend on."}
  - {kind: video, title: "How AWS Minimizes the Blast Radius of Failures", url: "https://www.youtube.com/watch?v=swQbA4zub20", source: AWS re:Invent 2018, minutes: 55, why: "Peter Vosshall on regions, zones and cells as nested walls."}
interview:
  - q: Make a user-profile service available in the US and the EU at the same time.
    level: staff
    a: I give every user a home region, by place of residence. Their writes go there, and the other region gets a copy asynchronously, so that reading is fast everywhere. A write that arrives in the wrong region is forwarded, which costs one round trip and is rare. If a region fails, the copy in the other one is promoted for those users, with a loss of the last few seconds. I'd state that figure openly. If the law forbids the data to leave the EU, there's no copy in the US, and a second EU region takes that role.
  - q: Management wants to survive the failure of a whole region. What do you ask first?
    level: staff
    a: How long may it take, and how much data may be lost? From minutes and seconds follows an expensive permanent operation in two regions, and from hours and minutes a much cheaper standby. Then I ask what the other region would depend on, that is, logins, DNS, deployment, third parties. And whether anyone is prepared to practise the switch-over every quarter, because without that the money is wasted. Often three zones in one region are the better investment for the first years.
---
A bakery opens a second branch in Tokyo. Ovens, flour and staff are quickly found.

Then the first customer comes with a voucher from Hamburg. *Is it still valid?* You have to ring Hamburg. And tomorrow the line is dead.

It's just the same with software. Setting up servers in a second region takes an afternoon. **Sharing what they know** takes years.

## Three reasons, three designs

"We need multi-region" can mean very different things. Ask first.

:::compare
title: Why?
tabs:
  - label: Closer
    text: |
      Users in Sydney wait 250 ms for each round trip.

      Often a **CDN** and read copies are enough. Writing may stay where it is, because people read far more than they write.
  - label: Safer
    text: |
      The service must survive the failure of a whole region.

      You need a **complete copy**, with data and with reserve. And you have to be able to switch over.
  - label: The law
    text: |
      Data of certain people may not leave a country.

      You need **separation** and not copies. Two almost independent systems with one name.
:::

The second and the third even contradict each other: one wants to copy the data everywhere, and the other forbids it. In that case the second copy has to be in another region of the *same* legal area.

## Who may write?

Reading in many places is easy: make a copy, accept a small delay. For writing there are three answers, and each hurts in a different place.

:::slides
title: Three ways of writing with two regions
nodes:
  a: user 0,0 Mia | Berlin
  b: user 0,3 Ben | New York
  e: region 5.4,0 Europe
  u: region 5.4,3 USA
  c: note 10.8,1.5 Conflict?
frames:
  - title: "One region writes"
    text: All changes go to Europe. Simple and unambiguous. Ben waits 90 ms longer each time, and if Europe fails, nobody can save.
    links: ["a ~> e: write", "b ~> e: write", "e ~> u: copy"]
  - title: "Both write everything"
    text: Fast for everybody. But if Mia and Ben change the same thing in the same second, there are two truths, and somebody has to lose.
    links: ["a ~> e: title = A", "b ~> u: title = B", "e <-> u"]
    hot: [c]
  - title: "Everyone has a home"
    text: Mia's data is written in Europe and Ben's in the USA. For each piece of data there's **exactly one** place that decides, so there are no conflicts.
    links: ["a ~> e: Mia", "b ~> u: Ben", "e <-> u: copies"]
  - title: "Shared things"
    text: "Mia and Ben are working on one document. It needs a home too, and one of them will be further away from it."
    links: ["b ~> e: document lives here", "a ~> e"]
:::

The third way, the **home region**, is used by a great many systems. It breaks a global problem down into many small local ones. A fourth is a database that agrees across continents before confirming, such as Spanner. That makes it right and simple to program, and every write costs a round trip.

:::bars
title: Typical round trips between regions
unit: ms
caption: "Orders of magnitude. In your cloud, measure them yourself."
items:
  - {label: "Same city", value: 1}
  - {label: "Frankfurt – Ireland", value: 25}
  - {label: "Frankfurt – US East", value: 90}
  - {label: "Frankfurt – Singapore", value: 160}
  - {label: "Frankfurt – Sydney", value: 250}
:::

:::quiz
questions:
  - q: "A shop wants to write in both regions and take \"the last change wins\" in case of a conflict. What goes wrong with stock levels?"
    options: ["Nothing", "It's too slow", "Clocks aren't needed for that", "Two sales at the same time: both write \"4 left\", and one is lost, although two were sold"]
    answer: 4
    why: "\"The last one wins\" throws away a change. That's acceptable for a profile picture. For counts, one of them has to be in charge, or you send differences (−1) instead of totals."
  - q: "Why not simply wait until the other region has confirmed every write?"
    options: ["It's not possible", "Every save would then take around 90 ms or more longer, and if the connection is cut nobody could write", "It's insecure", "It costs licences"]
    answer: 2
    why: "For rare, important writes it can be right. For every click it's too expensive."
:::

## Evacuating a region

One morning, region Europe hardly responds any more. What now?

:::order
prompt: An orderly evacuation. In which order?
items:
  - Decide that it's bad enough, by a rule agreed beforehand
  - "Stop writing in the ailing region (lock it out)"
  - Check how far the copy in the other one has got
  - Promote the copy for the users affected
  - Direct the traffic there step by step
  - "Later: compare the data and bring it back"
why: "The second step is skipped in the rush and leads to two regions writing at the same time. And most of the time is lost at the first one, because nobody wants to make the decision. That's why the rule has to exist beforehand."
:::

Three things decide whether it succeeds, and none of them is a program:

**Is there room?** If each of two regions is 70% full, one can't take over 140%. You're paying for idle machines all year round. If you've got three regions, each needs only half of another's load in reserve.

**What does it secretly depend on?** Your service is running in the USA. But logins are checked in Europe. Or the button for switching over is hosted there.

:::cards
title: Hidden ties to the ailing region
items:
  - {front: "Login", back: "Is there one central login service? Then nobody will get in anywhere, not even you."}
  - {front: "The cloud provider's control panel", back: "For some services, changes are controlled from a single region. What's running continues, but new things can't be created. So have everything created **beforehand**."}
  - {front: "Your own deployment", back: "If the build server is in the failed region, you can't roll out a correction."}
  - {front: "A third party", back: "The payment provider has perhaps only one region, namely the same one."}
:::

**Has it been practised?** A region that you evacuate every quarter on a Tuesday morning is a tool. A region that has never been tried out is a line in a presentation.

:::note
kind: insight
title: Three zones first
text: "A region consists of several zones, that is, separate data centres a few kilometres apart. Between them, it's only one or two milliseconds, so you can wait for confirmations. For most companies, three well-used zones bring more than a half-hearted second region, for a fraction of the effort."
:::

:::think
prompt: |
  A bank from Germany opens in Brazil. Brazilian customer data should stay in Brazil. The fraud department in Frankfurt would nevertheless like to compare patterns across all customers, and a German customer on holiday in Rio wants to see their account. How do you divide it up?
answer: |
  Every customer has a home: Germans in Frankfurt, Brazilians in São Paulo, each with a second region in the **same** legal area for emergencies. The accounts are thus completely separate, and a failure in one country doesn't affect the other. All that's shared is a small directory, "account number → home", without personal data.

  The German customer in Rio is forwarded to Frankfurt. That takes around 200 ms per round trip and is quite all right for looking at a balance. Copying their data to Brazil would be the wrong solution. It's better for the page to make few requests, which the server in Rio could combine.

  For fraud, the raw data doesn't travel, but the result does. Each region calculates its own patterns, such as risk scores or statistics without names, and sends only these to Frankfurt. Whether that's enough for "stays in Brazil" isn't for the architect to decide but for the lawyers. So ask them before the first diagram, because their answer determines all the rest.
:::
