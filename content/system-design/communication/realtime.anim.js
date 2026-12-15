anim("Polling, SSE and WebSockets", (a) => {
  const c = a.box(230, 300, { label: "client", color: "blue", w: 170, h: 100 });
  const s = a.box(1050, 300, { label: "server", color: "green", w: 170, h: 100 });
  const name = a.text(640, 110, "", { size: 34, weight: 800 });
  const cost = a.text(640, 500, "", { size: 26, mono: true, color: "muted" });
  a.show([c, s]); a.show([name, cost]);
  a.say("The server has news for the client. HTTP normally only lets the **client** ask.");
  a.set(name, "Short polling");
  a.say("**Polling**: ask every few seconds. Simple, but most answers are empty and news arrives late.");
  for (let i = 0; i < 3; i++) { a.send(c, s, { color: "ping", label: "new?", dur: 0.6 }); a.send(s, c, { color: "muted", label: "no", dur: 0.6 }); }
  a.set(cost, "many requests, mostly wasted", { color: "err" });
  a.set(name, "Long polling");
  a.say("**Long polling**: the server holds the request open until there is something to say.");
  a.send(c, s, { color: "ping", label: "new?" }); a.pulse(s); a.wait(2); a.send(s, c, { color: "res", label: "yes!" });
  a.set(cost, "one reply, then ask again", { color: "muted" });
  a.set(name, "Server-sent events");
  a.say("**SSE**: one request, and the server streams events down it. One direction, with automatic reconnect.");
  a.send(c, s, { label: "subscribe" });
  for (let i = 1; i <= 3; i++) a.send(s, c, { color: "res", label: `event ${i}`, dur: 0.6 });
  a.set(cost, "good for feeds and token streaming", { color: "res" });
  a.set(name, "WebSocket");
  a.say("**WebSocket**: one connection, **both directions**, low overhead. Good for chat and games.");
  a.show(a.link(c, s, { arrow: false, color: "data", width: 6 }));
  a.all(() => { a.send(c, s, { color: "req" }); a.send(s, c, { color: "res" }); });
  a.all(() => { a.send(c, s, { color: "req" }); a.send(s, c, { color: "res" }); });
  a.set(cost, "but the server must hold every connection", { color: "ping" });
});
