// %% [lab] 45 | Lock down an API
// %% [task] Deny by default, check ownership
// Users `ada` and `bo` (password `pw`, role USER) and `root` (role ADMIN). `GET /health` is public.
// `GET /notes/{id}` needs a login and returns the note only to its owner; anyone else gets **404**.
// `/admin/**` needs ADMIN. Every other path needs a login.
// %% [starter]
import java.util.Map;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.*;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication
class App {}

@Configuration
class SecurityConfig {
    @Bean
    SecurityFilterChain chain(HttpSecurity http) throws Exception {
        return http.authorizeHttpRequests(a -> a.anyRequest().permitAll()).httpBasic(Customizer.withDefaults()).build();
    }

    @Bean
    UserDetailsService users() {
        return new InMemoryUserDetailsManager(
            User.withUsername("ada").password("{noop}pw").roles("USER").build(),
            User.withUsername("bo").password("{noop}pw").roles("USER").build(),
            User.withUsername("root").password("{noop}pw").roles("ADMIN").build());
    }
}

@RestController
class Api {
    private final Map<Long, String[]> notes = Map.of(1L, new String[] {"ada", "ada's note"}, 2L, new String[] {"bo", "bo's note"});

    @GetMapping("/health") String health() { return "ok"; }
    @GetMapping("/admin/stats") String stats() { return "stats"; }
    @GetMapping("/notes/{id}") String note(@PathVariable long id) { return notes.get(id)[1]; }
}
// %% [hint]
// `requestMatchers("/health").permitAll().requestMatchers("/admin/**").hasRole("ADMIN").anyRequest().authenticated()`; add a `Principal` parameter and throw `ResponseStatusException(HttpStatus.NOT_FOUND)`.
// %% [solution]
import java.security.Principal;
import java.util.Map;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.*;
import org.springframework.http.HttpStatus;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@SpringBootApplication
class App {}

@Configuration
class SecurityConfig {
    @Bean
    SecurityFilterChain chain(HttpSecurity http) throws Exception {
        return http.authorizeHttpRequests(a -> a
                .requestMatchers("/health", "/error").permitAll()
                .requestMatchers("/admin/**").hasRole("ADMIN")
                .anyRequest().authenticated())
            .httpBasic(Customizer.withDefaults())
            .build();
    }

    @Bean
    UserDetailsService users() {
        return new InMemoryUserDetailsManager(
            User.withUsername("ada").password("{noop}pw").roles("USER").build(),
            User.withUsername("bo").password("{noop}pw").roles("USER").build(),
            User.withUsername("root").password("{noop}pw").roles("ADMIN").build());
    }
}

@RestController
class Api {
    private final Map<Long, String[]> notes = Map.of(1L, new String[] {"ada", "ada's note"}, 2L, new String[] {"bo", "bo's note"});

    @GetMapping("/health") String health() { return "ok"; }
    @GetMapping("/admin/stats") String stats() { return "stats"; }

    @GetMapping("/notes/{id}")
    String note(@PathVariable long id, Principal caller) {
        var note = notes.get(id);
        if (note == null || !note[0].equals(caller.getName())) throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        return note[1];
    }
}
// %% [check]
import org.springframework.boot.SpringApplication;
import org.springframework.web.client.RestClient;

class Check {
    public static void main(String[] args) {
        try (var ctx = SpringApplication.run(App.class, "--server.port=0", "--spring.main.banner-mode=off", "--logging.level.root=error")) {
            var client = RestClient.create("http://127.0.0.1:" + ctx.getEnvironment().getProperty("local.server.port"));
            java.util.function.BiFunction<String, String, Integer> get = (user, path) -> {
                var request = client.get().uri(path);
                if (user != null) request.headers(h -> h.setBasicAuth(user, "pw"));
                return request.exchange((req, res) -> res.getStatusCode().value());
            };
            Expect.equal(200, get.apply(null, "/health"), "health is public");
            Expect.equal(401, get.apply(null, "/notes/1"), "notes need a login");
            Expect.equal(200, get.apply("ada", "/notes/1"), "owner reads");
            Expect.equal(404, get.apply("bo", "/notes/1"), "someone else must not");
            Expect.equal(404, get.apply("ada", "/notes/99"), "missing note");
            Expect.equal(403, get.apply("ada", "/admin/stats"), "users are not admins");
            Expect.equal(200, get.apply("root", "/admin/stats"), "admins are");
            Expect.equal(401, get.apply(null, "/anything-new"), "deny by default");
        }
    }
}
