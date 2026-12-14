// %% [lab] 45 | Count the queries
// %% [task] Remove the N+1
// `Library.report()` returns `"author:count"` lines, sorted by author. It works, but runs one query per
// author. Make it use **one** query, including authors with no books.
// %% [starter]
import jakarta.persistence.*;
import java.util.*;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Entity
class Author {
    @Id Long id;
    String name;
    @OneToMany(mappedBy = "author") List<Book> books = new ArrayList<>();
    protected Author() {}
    Author(Long id, String name) { this.id = id; this.name = name; }
}

@Entity
class Book {
    @Id Long id;
    @ManyToOne(fetch = FetchType.LAZY) Author author;
    protected Book() {}
    Book(Long id, Author author) { this.id = id; this.author = author; }
}

interface Authors extends JpaRepository<Author, Long> {}

@Service
class Library {
    private final Authors authors;
    Library(Authors authors) { this.authors = authors; }

    @Transactional(readOnly = true)
    public List<String> report() {
        return authors.findAll().stream().map(a -> a.name + ":" + a.books.size()).sorted().toList();
    }
}
// %% [hint]
// `@Query("select distinct a from Author a left join fetch a.books")`, or select `a.name, count(b)` grouped by author.
// %% [solution]
import jakarta.persistence.*;
import java.util.*;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Entity
class Author {
    @Id Long id;
    String name;
    @OneToMany(mappedBy = "author") List<Book> books = new ArrayList<>();
    protected Author() {}
    Author(Long id, String name) { this.id = id; this.name = name; }
}

@Entity
class Book {
    @Id Long id;
    @ManyToOne(fetch = FetchType.LAZY) Author author;
    protected Book() {}
    Book(Long id, Author author) { this.id = id; this.author = author; }
}

interface Authors extends JpaRepository<Author, Long> {
    @Query("select concat(a.name, ':', count(b.id)) from Author a left join a.books b group by a.id, a.name order by a.name")
    List<String> bookCounts();
}

@Service
class Library {
    private final Authors authors;
    Library(Authors authors) { this.authors = authors; }

    @Transactional(readOnly = true)
    public List<String> report() { return authors.bookCounts(); }
}
// %% [check]
import jakarta.persistence.EntityManagerFactory;
import java.util.List;
import org.hibernate.SessionFactory;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.transaction.support.TransactionTemplate;

class Check {
    @SpringBootApplication
    static class TestApp {}

    public static void main(String[] args) {
        try (var ctx = SpringApplication.run(TestApp.class, "--spring.datasource.url=jdbc:h2:mem:j;DB_CLOSE_DELAY=-1",
                "--spring.jpa.hibernate.ddl-auto=create", "--spring.jpa.properties.hibernate.generate_statistics=true",
                "--spring.jpa.open-in-view=false", "--spring.main.web-application-type=none",
                "--spring.main.banner-mode=off", "--logging.level.root=error")) {
            var em = org.springframework.orm.jpa.SharedEntityManagerCreator.createSharedEntityManager(ctx.getBean(EntityManagerFactory.class));
            ctx.getBean(TransactionTemplate.class).executeWithoutResult(tx -> {
                long book = 1;
                for (long a = 1; a <= 10; a++) {
                    var author = new Author(a, "a%02d".formatted(a));
                    em.persist(author);
                    for (int b = 0; b < a % 3; b++) em.persist(new Book(book++, author));
                }
            });
            var stats = ctx.getBean(EntityManagerFactory.class).unwrap(SessionFactory.class).getStatistics();
            stats.clear();
            List<String> report = ctx.getBean(Library.class).report();
            Expect.equal(10, report.size(), "every author, including those with no books");
            Expect.equal("a01:1", report.get(0), "first line");
            Expect.equal("a03:0", report.get(2), "an author without books");
            Expect.that(stats.getPrepareStatementCount() <= 1, "one query, ran " + stats.getPrepareStatementCount());
        }
    }
}
