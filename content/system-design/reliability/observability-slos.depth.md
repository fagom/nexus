## Decisions and trade-offs

- **What the objective measures:** choose an indicator users feel, such as successful checkouts, over server uptime.
- **How high:** each extra nine costs much more and slows delivery.
- **Sampling and retention** trade detail against money; telemetry can rival the cost of the service.

## How it fails

Dashboards are green while users cannot log in, because nothing measured that path. Alerts on causes fire constantly and real problems are lost among them. A user id as a metric label explodes the number of time series during an incident. Logs contain tokens and personal data.

## In production

Alert on how fast the error budget is burning, link each page to a runbook, and delete alerts nobody acts on. Carry a trace id across services and into logs. Check the monitoring itself works when the thing it monitors is down. Agree in advance what happens when the budget is spent, or the objective is only decoration.

## At large companies

Google's SRE book proposes four signals to watch for a user-facing system (latency, traffic, errors and saturation). Amazon's guidance on instrumentation has services record a request's trace id and pass it to everything they call.
