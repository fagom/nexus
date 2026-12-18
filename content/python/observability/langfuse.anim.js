anim("Langfuse", (a) => {
  const app = a.box(150, 250, { label: "your app", sub: "spans", color: "violet", w: 200, h: 110 });
  const otlp = a.box(480, 250, { label: "OTLP / HTTP", sub: "Basic auth: keys", color: "orange", w: 240, h: 100 });
  const lf = a.box(850, 250, { label: "Langfuse", sub: "localhost:3100", shape: "db", color: "teal", w: 230, h: 140 });
  const ui = a.box(1130, 420, { label: "web UI", color: "green", w: 200 });
  const lab = a.box(150, 450, { label: "lab spans", sub: "labelled by the API", color: "slate", w: 250, h: 100 });
  const env = a.text(600, 470, "", { size: 26, mono: true, weight: 700 });
  a.say("Langfuse is an open-source backend for traces, sessions and scores. You can run it yourself.");
  a.show(lf); a.show(env); a.set(env, "./nexus observability up", { color: "res" });
  a.say("The app speaks the **OpenTelemetry** protocol, so the backend can be swapped.");
  a.show([app, otlp]); a.show([a.link(app, otlp), a.link(otlp, lf)]); a.send(app, otlp, { color: "data" }); a.send(otlp, lf, { color: "data" });
  a.say("The sandbox has no network, so lab spans come out through the API, which forwards them.");
  a.show(lab); a.send(lab, otlp, { color: "ping" });
  a.say("Tracing is off unless the host and both keys are set, and a failure never breaks a lab.");
  a.paint(otlp, "slate");
  a.say("In the UI: filter by user, session, latency or error, open a trace, and attach scores.");
  a.show(ui); a.show(a.link(lf, ui)); a.pulse(ui);
});
