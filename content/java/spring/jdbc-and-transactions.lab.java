// %% [lab] 45 | Atomic transfers
// %%
import org.h2.jdbcx.JdbcDataSource;
import org.springframework.jdbc.core.simple.JdbcClient;

class Main {
    record Account(int id, long cents) {}

    public static void main(String[] args) {
        var ds = new JdbcDataSource();
        ds.setURL("jdbc:h2:mem:demo;DB_CLOSE_DELAY=-1");
        var db = JdbcClient.create(ds);
        db.sql("create table account(id int primary key, cents bigint)").update();
        db.sql("insert into account values (?, ?)").params(1, 500).update();
        System.out.println(db.sql("select * from account where id = :id").param("id", 1).query(Account.class).single());
    }
}
// %% [task] A transfer that cannot half happen
// Make `Transfers.move(from, to, cents)` atomic. If the source lacks funds or either account does not
// exist, throw `IllegalStateException` and change nothing. It must stay correct when called
// concurrently.
// %% [starter]
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;

@Service
class Transfers {
    private final JdbcClient db;
    Transfers(JdbcClient db) { this.db = db; }

    public void move(int from, int to, long cents) {
        db.sql("update account set cents = cents - ? where id = ?").params(cents, from).update();
        db.sql("update account set cents = cents + ? where id = ?").params(cents, to).update();
    }
}
// %% [hint]
// `@Transactional`, and `update ... set cents = cents - ? where id = ? and cents >= ?` returns 0 rows when it cannot.
// %% [solution]
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
class Transfers {
    private final JdbcClient db;
    Transfers(JdbcClient db) { this.db = db; }

    @Transactional
    public void move(int from, int to, long cents) {
        int debited = db.sql("update account set cents = cents - ? where id = ? and cents >= ?").params(cents, from, cents).update();
        if (debited != 1) throw new IllegalStateException("cannot debit " + from);
        int credited = db.sql("update account set cents = cents + ? where id = ?").params(cents, to).update();
        if (credited != 1) throw new IllegalStateException("cannot credit " + to);
    }
}
// %% [check]
import java.util.concurrent.*;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.simple.JdbcClient;

class Check {
    @SpringBootApplication(scanBasePackages = "none")
    @Import(Transfers.class)
    static class TestApp {}

    public static void main(String[] args) throws Exception {
        try (var ctx = SpringApplication.run(TestApp.class, "--spring.datasource.url=jdbc:h2:mem:t;DB_CLOSE_DELAY=-1;LOCK_TIMEOUT=5000",
                "--spring.main.web-application-type=none", "--spring.main.banner-mode=off", "--logging.level.root=error")) {
            var db = ctx.getBean(JdbcClient.class);
            db.sql("create table account(id int primary key, cents bigint)").update();
            db.sql("insert into account values (1, 100), (2, 0)").update();
            var transfers = ctx.getBean(Transfers.class);
            java.util.function.Function<Integer, Long> balance = id -> db.sql("select cents from account where id = ?").param(id).query(Long.class).single();
            try {
                transfers.move(1, 99, 10);
                Expect.that(false, "an unknown destination must fail");
            } catch (IllegalStateException expected) { }
            Expect.equal(100L, balance.apply(1), "the debit is rolled back");
            var ok = new java.util.concurrent.atomic.AtomicInteger();
            try (var pool = Executors.newFixedThreadPool(8)) {
                for (int i = 0; i < 20; i++) pool.submit(() -> {
                    try { transfers.move(1, 2, 10); ok.incrementAndGet(); } catch (IllegalStateException e) { }
                });
            }
            Expect.equal(10, ok.get(), "exactly ten transfers fit in the balance");
            Expect.equal(0L, balance.apply(1), "never below zero");
            Expect.equal(100L, balance.apply(2), "all received");
        }
    }
}
