// %% [lab] 45 | Validate and explain
// %%
import jakarta.validation.*;
import jakarta.validation.constraints.*;

class Main {
    record Signup(@NotBlank String name, @Min(18) int age) {}

    public static void main(String[] args) {
        try (var factory = Validation.byDefaultProvider().configure()
                .messageInterpolator(new org.hibernate.validator.messageinterpolation.ParameterMessageInterpolator())
                .buildValidatorFactory()) {
            factory.getValidator().validate(new Signup("", 3))
                .forEach(v -> System.out.println(v.getPropertyPath() + " " + v.getMessage()));
        }
    }
}
// %% [task] Field errors as Problem Details
// `POST /users` takes `{"name","email","age"}`: name not blank, email well formed, age at least 13.
// Invalid input returns 400 with a `ProblemDetail` whose property `errors` is a list of the invalid
// field names, sorted. A `DuplicateEmail` (throw it for `taken@example.com`) returns 409. Valid input
// returns 201.
// %% [starter]
import jakarta.validation.Valid;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication
class App {}

record NewUser(String name, String email, int age) {}
class DuplicateEmail extends RuntimeException {}

@RestController
class Users {
    @PostMapping("/users")
    @ResponseStatus(HttpStatus.CREATED)
    void create(@RequestBody NewUser user) {
        if (user.email().equals("taken@example.com")) throw new DuplicateEmail();
    }
}
// %% [hint]
// Constraints on the record, `@Valid` on the parameter, and an advice handling `MethodArgumentNotValidException` and `DuplicateEmail`; `problem.setProperty("errors", list)`.
// %% [solution]
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.*;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication
class App {}

record NewUser(@NotBlank String name, @NotBlank @Email String email, @Min(13) int age) {}
class DuplicateEmail extends RuntimeException {}

@RestController
class Users {
    @PostMapping("/users")
    @ResponseStatus(HttpStatus.CREATED)
    void create(@Valid @RequestBody NewUser user) {
        if (user.email().equals("taken@example.com")) throw new DuplicateEmail();
    }
}

@RestControllerAdvice
class Errors {
    @ExceptionHandler(MethodArgumentNotValidException.class)
    ProblemDetail invalid(MethodArgumentNotValidException e) {
        var problem = ProblemDetail.forStatusAndDetail(HttpStatus.BAD_REQUEST, "Invalid request");
        problem.setProperty("errors", e.getBindingResult().getFieldErrors().stream().map(f -> f.getField()).distinct().sorted().toList());
        return problem;
    }

    @ExceptionHandler(DuplicateEmail.class)
    ProblemDetail duplicate() {
        return ProblemDetail.forStatusAndDetail(HttpStatus.CONFLICT, "That email is already registered");
    }
}
// %% [check]
import java.util.Map;
import org.springframework.boot.SpringApplication;
import org.springframework.http.MediaType;
import org.springframework.web.client.RestClient;

class Check {
    public static void main(String[] args) {
        try (var ctx = SpringApplication.run(App.class, "--server.port=0", "--spring.main.banner-mode=off", "--logging.level.root=error")) {
            var client = RestClient.create("http://127.0.0.1:" + ctx.getEnvironment().getProperty("local.server.port"));
            java.util.function.Function<Object, String> post = body -> client.post().uri("/users").contentType(MediaType.APPLICATION_JSON)
                .body(body).exchange((req, res) -> res.getStatusCode().value() + " " + new String(res.getBody().readAllBytes()));
            Expect.that(post.apply(Map.of("name", "Ada", "email", "ada@example.com", "age", 30)).startsWith("201"), "valid user");
            var bad = post.apply(Map.of("name", " ", "email", "nope", "age", 5));
            Expect.that(bad.startsWith("400") && bad.replace(" ", "").contains("\"errors\":[\"age\",\"email\",\"name\"]"), "400 with sorted field names, got " + bad);
            var dup = post.apply(Map.of("name", "B", "email", "taken@example.com", "age", 30));
            Expect.that(dup.startsWith("409") && !dup.contains("Exception"), "409 without internals, got " + dup);
        }
    }
}
