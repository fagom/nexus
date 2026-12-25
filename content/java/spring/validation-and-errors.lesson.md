---
title: The gate at the metro
level: intermediate
minutes: 9
summary: "The gate checks simple things: ticket valid, right direction, enough credit. Whoever fails learns at once why. That's how your interface should receive input, and its error messages should help the developer who sees them at 11 at night."
outcomes:
  - Check input with annotations
  - Distinguish format checks from rules
  - Give all errors the same shape
  - Reveal nothing internal
key_points:
  - Check at the edge, once, completely.
  - Form with annotations, rules in the service, uniqueness in the database.
  - All errors at once, not one after the other.
  - One shape for all errors. RFC 9457.
  - Details in the log, a number for the user.
references:
  - {kind: docs, title: "Error Responses", url: "https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-ann-rest-exceptions.html", source: Spring, minutes: 10, why: "ProblemDetail and how Spring fills it."}
  - {kind: docs, title: "RFC 9457: Problem Details for HTTP APIs", url: "https://www.rfc-editor.org/rfc/rfc9457", source: IETF, minutes: 15, why: "The standard for error answers. Section 3 is enough."}
  - {kind: docs, title: "Validation", url: "https://docs.spring.io/spring-boot/reference/io/validation.html", source: Spring Boot, minutes: 5, why: "How the annotations are switched on."}
interview:
  - q: Where do you validate?
    level: intermediate
    a: "On three levels. The form at the edge with Bean Validation: mandatory, length, range. Business rules in the service, because they need data, for example whether the credit's enough. And what must hold under all circumstances in the database too, unique, not null, foreign keys, because two requests at the same time can both pass the check in the code."
  - q: What belongs in an error answer, and what doesn't?
    level: beginner
    a: "A stable code for machines, an understandable sentence, for input errors all the fields affected, and a trace ID for asking. Not in there: stack trace, SQL, class names, paths, or whether an email exists when logging in. That goes into the log, under the same ID."
---
At the metro gate nobody asks whether you're a good person. The gate checks simple things: Is the ticket valid? Not expired? Enough credit? If something's wrong, it says so **immediately** and **exactly**: "Balance too low: ₹12, at least ₹20 needed."

A bad gate only shows a red light. You stand there and guess.

## The form: with annotations

```java
import jakarta.validation.*; import jakarta.validation.constraints.*;
record NewOrder(@NotBlank String product, @Min(1) @Max(100) int quantity, @Email @NotNull String email) {}

var validator = Validation.byDefaultProvider().configure()
    .messageInterpolator(new org.hibernate.validator.messageinterpolation.ParameterMessageInterpolator())
    .buildValidatorFactory().getValidator();
validator.validate(new NewOrder(" ", 0, "asha")).stream()
    .map(v -> v.getPropertyPath() + ": " + v.getMessage()).sorted().toList()
// [email: must be a well-formed email address, product: must not be blank, quantity: must be greater than or equal to 1]
```

In a controller, `@Valid @RequestBody NewOrder body` is all you need. If something's wrong, your method isn't even called, and the client gets a 400.

All three errors at once. Whoever reports only the first makes the user submit three times.

:::note
kind: warning
title: Three small traps
text: "Without `@Valid`, the annotations are only decoration. In a nested object, you need `@Valid` again on the field. And nearly all of them accept `null`: `@Email` lets null through, so add `@NotNull`."
:::

## Three levels

:::slides
title: Who checks what?
nodes:
  c: client 0,1.4 Request
  g: guardrail 4.2,1.4 Form | annotations
  s: service 8.4,1.4 Rules | service
  d: db 12.6,1.4 Constraints | database
frames:
  - title: "Form"
    text: "Quantity between 1 and 100? Can be decided without any further knowledge. → 400"
    links: ["c ~> g"]
    hot: [g]
  - title: "Rules"
    text: "Is there enough stock? Does this customer have credit? Needs data. → 409 or 422"
    links: ["c -> g", "g ~> s"]
    hot: [s]
  - title: "Constraints"
    text: "Is the email unique? Two requests at the same moment both ask \"is it there?\", both hear \"no\". Only `UNIQUE` in the database is certain. → 409"
    links: ["c -> g", "g -> s", "s ~> d"]
    hot: [d]
:::

:::sort
prompt: Where does the check belong?
buckets: [Annotation, Service, Database]
items:
  - {text: "Name at most 100 characters", into: Annotation, why: "Pure form."}
  - {text: "Delivery date isn't a public holiday", into: Service, why: "Needs a calendar."}
  - {text: "Every invoice number only once", into: Database, why: "Under all circumstances, even with an import by script."}
  - {text: "Discount only for customers of more than a year", into: Service, why: "Rule with data."}
  - {text: "End date after start date", into: Annotation, why: "Needs only the object itself: `@AssertTrue` on a method, or in the record's constructor."}
:::

## One shape for all errors

For this there's a standard, **Problem Details** (RFC 9457), and Spring has it built in:

```text
HTTP/1.1 400
Content-Type: application/problem+json
{
  "type": "https://shop.example/errors/invalid-order",
  "title": "Invalid order",
  "status": 400,
  "detail": "2 fields are invalid",
  "errors": [ {"field": "quantity", "message": "must be at least 1"},
              {"field": "email", "message": "is not an email address"} ],
  "traceId": "4bf92f35"
}
```

And **one** place that turns exceptions into this:

```text
@RestControllerAdvice
class Errors {
    @ExceptionHandler
    ProblemDetail notFound(OrderNotFound e) {
        var p = ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, "There is no order " + e.id());
        p.setTitle("Order not found");
        return p;
    }

    @ExceptionHandler
    ProblemDetail unexpected(Exception e) {
        log.error("unexpected", e);                                             // everything, for us
        return ProblemDetail.forStatusAndDetail(HttpStatus.INTERNAL_SERVER_ERROR, "Something went wrong");  // little, for them
    }
}
```

(In real life, extend `ResponseEntityExceptionHandler`, so that Spring's own exceptions such as a wrong method don't end up as 500.)

:::compare
title: What does the message reveal?
tabs:
  - label: Too much
    text: |
      `PSQLException: duplicate key value violates unique constraint "users_email_key" at com.shop.UserRepo:41`

      An attacker now knows: PostgreSQL, table name, column, structure. And that this email has an account.
  - label: Too little
    text: |
      `Error`

      The developer rings you up.
  - label: Right
    text: |
      `409: This booking was already changed by somebody else. Please reload. (trace 4bf92f35)`

      What happened, what to do, and a number with which you find all the details in your log.
:::

:::quiz
questions:
  - q: "At login: \"This email doesn't exist\" or \"Wrong password\". What's wrong with these two messages?"
    options: ["Nothing, they're helpful", "Too long", "They reveal who has an account. Better the same for both: \"Email or password wrong\"", "Wrong code"]
    answer: 3
    why: "With a list of a million addresses, somebody would find out all your customers. The answer time should be similar too."
  - q: "The browser checks the form already. Do you still need the check on the server?"
    options: ["No, that'd be double", "Only for payments", "Yes: anybody can send a request without your form. The one in the browser is comfort, the one on the server is protection", "Only in tests"]
    answer: 3
    why: "One line of `curl` goes round every form."
:::

:::order
prompt: "An error message a developer likes"
items:
  - "What went wrong"
  - "At which field or thing"
  - "What was expected"
  - "What can I do now? (correct, wait, contact you)"
  - "A number to ask with"
why: "Imagine you're the other one, at 11 at night, and nobody from your team can be reached."
:::

:::video
youtube_id: CyQInfhvAw8
title: "Spring Boot Validations | Bean Validation | Custom Validation | Exception Handling"
channel: The Curious Coder
minutes: 45
why: "In depth, with annotations of your own and handling in one place."
:::

:::think
prompt: |
  Registration: the code asks `if (repo.existsByEmail(email)) throw new EmailTaken();`, then `repo.save(user)`. On a day with a lot of traffic there are three accounts with the same email. The table has no `UNIQUE`. Explain, and repair. What does the user see at the end?
answer: |
  Someone double-clicks. Two requests, two threads:

  1. A: "is it there?" → no
  2. B: "is it there?" → no
  3. A saves. B saves.

  "Check, then act", again. `@Transactional` doesn't help here: with the usual isolation, A doesn't see what B hasn't committed yet.

  The repair is in the **database**, since only it sees both: `CREATE UNIQUE INDEX … ON users (lower(email))`. With `lower`, so that `Asha@x.in` and `asha@x.in` are the same. (Beforehand, clean up the existing duplicates, otherwise the index can't be created.)

  Now B's `save` throws a `DataIntegrityViolationException`. Catch it in **this** place and turn it into `EmailTaken` → 409. Otherwise the user sees "500, something went wrong".

  Is the check beforehand still any good? Yes: as a friendly, quick answer in 99.9% of cases. But it's no longer the protection.

  And the double click? For the user the second one isn't an error. They only wanted to register. An idempotency key in the form, and the second request gets the same answer as the first: "Welcome". That's the best error message: none.
:::
