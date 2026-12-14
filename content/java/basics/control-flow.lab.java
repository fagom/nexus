// %% [lab] 20 | Switch expressions and guards
// %%
class Main {
    enum Day { MON, TUE, WED, THU, FRI, SAT, SUN }

    public static void main(String[] args) {
        for (var day : Day.values()) {
            var kind = switch (day) {
                case SAT, SUN -> "weekend";
                case MON, TUE, WED, THU, FRI -> "work";
            };
            System.out.print(day + "=" + kind + " ");
        }
    }
}
// %% [task] Retry decision
// Write `Retry.decide(int status, int attempt)` returning `"ok"`, `"retry"` or `"fail"`.
// 2xx is ok. 429 and 5xx (except 501) are retried while `attempt` is below 3. Everything else fails.
// %% [starter]
class Retry {
    static String decide(int status, int attempt) {
        return status == 200 ? "ok" : "retry";
    }
}
// %% [hint]
// Handle the success case first, then the retryable ones; fail is what is left.
// %% [solution]
class Retry {
    static String decide(int status, int attempt) {
        if (status >= 200 && status < 300) return "ok";
        boolean retryable = status == 429 || (status >= 500 && status != 501);
        return retryable && attempt < 3 ? "retry" : "fail";
    }
}
// %% [check]
class Check {
    public static void main(String[] args) {
        Expect.equal("ok", Retry.decide(204, 1), "204");
        Expect.equal("retry", Retry.decide(503, 1), "503, first attempt");
        Expect.equal("retry", Retry.decide(429, 2), "429, second attempt");
        Expect.equal("fail", Retry.decide(503, 3), "no attempts left");
        Expect.equal("fail", Retry.decide(404, 1), "404 will not get better");
        Expect.equal("fail", Retry.decide(501, 1), "501 will not get better");
    }
}
