## 1
A run may last from minutes to days. Holding it in one process's memory means any deploy, crash or wait for approval loses it. The platform's job is to make such runs survive all three.

## 2
Each model reply and tool result is appended to a log. A new worker replays the log to reach the same state, much like durable workflow engines. Model calls are recorded too, since repeating one may give another answer.

## 3
Finished steps return their recorded results rather than running again, which saves money and avoids a different decision the second time. Tool code must therefore be written with replays in mind.

## 4
A crash between calling a tool and recording it causes a retry. The same key lets the payment or ticket system recognise it and do nothing twice.

## 5
One sandbox per run with limits on CPU, time and network means a bad script affects only itself. Credentials are added outside it. Destroy the sandbox when the run ends. Nothing from one run should be visible to another.

## 6
A sleeping run uses no compute. The approver sees the exact action and arguments, and a timeout decides what happens if nobody answers. Record who approved what, for audit. Keep approvals rare, or people stop reading them.

## 7
Without limits, a confused agent can loop for hours. Stop, save what was done and tell the user why. Show the user progress, so they can stop it early.
