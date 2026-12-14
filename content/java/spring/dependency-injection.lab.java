// %% [lab] 35 | Wire a container by hand and with Spring
// %%
import org.springframework.context.annotation.AnnotationConfigApplicationContext;

class Main {
    static class Clock { String now() { return "12:00"; } }
    static class Greeter {
        private final Clock clock;
        Greeter(Clock clock) { this.clock = clock; }
        String greet() { return "Hello at " + clock.now(); }
    }

    public static void main(String[] args) {
        try (var ctx = new AnnotationConfigApplicationContext()) {
            ctx.registerBean(Clock.class);
            ctx.registerBean(Greeter.class);
            ctx.refresh();
            System.out.println(ctx.getBean(Greeter.class).greet());
        }
    }
}
// %% [task] Choose an implementation
// There are two `Notifier`s. Make `Alerts` depend on the interface (constructor injection), with the
// e-mail notifier used by default, and add an `Audit` component that receives **every** notifier and
// returns their names sorted.
// %% [starter]
import org.springframework.stereotype.Component;

interface Notifier { String name(); }

@Component class EmailNotifier implements Notifier { public String name() { return "email"; } }
@Component class SmsNotifier implements Notifier { public String name() { return "sms"; } }

@Component
class Alerts {
    private final Notifier notifier;
    Alerts(Notifier notifier) { this.notifier = notifier; }
    String send(String text) { return notifier.name() + ":" + text; }
}

@Component
class Audit {
    java.util.List<String> channels() { return java.util.List.of(); }
}
// %% [hint]
// `@Primary` on one implementation; a constructor parameter of type `List<Notifier>` receives all of them.
// %% [solution]
import java.util.*;
import org.springframework.context.annotation.Primary;
import org.springframework.stereotype.Component;

interface Notifier { String name(); }

@Component @Primary class EmailNotifier implements Notifier { public String name() { return "email"; } }
@Component class SmsNotifier implements Notifier { public String name() { return "sms"; } }

@Component
class Alerts {
    private final Notifier notifier;
    Alerts(Notifier notifier) { this.notifier = notifier; }
    String send(String text) { return notifier.name() + ":" + text; }
}

@Component
class Audit {
    private final List<Notifier> all;
    Audit(List<Notifier> all) { this.all = all; }
    List<String> channels() { return all.stream().map(Notifier::name).sorted().toList(); }
}
// %% [check]
import java.util.*;
import org.springframework.context.annotation.AnnotationConfigApplicationContext;

class Check {
    public static void main(String[] args) {
        try (var ctx = new AnnotationConfigApplicationContext(EmailNotifier.class, SmsNotifier.class, Alerts.class, Audit.class)) {
            Expect.equal("email:disk full", ctx.getBean(Alerts.class).send("disk full"), "email is the default");
            Expect.equal(List.of("email", "sms"), ctx.getBean(Audit.class).channels(), "audit sees every notifier");
        }
    }
}
