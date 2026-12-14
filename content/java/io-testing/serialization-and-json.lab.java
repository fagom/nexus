// %% [lab] 30 | Records on the wire
// %%
import tools.jackson.databind.json.JsonMapper;

class Main {
    record User(long id, String name) {}

    public static void main(String[] args) {
        var mapper = JsonMapper.builder().build();
        var json = mapper.writeValueAsString(new User(7, "Ada"));
        System.out.println(json);
        System.out.println(mapper.readValue("{\"id\":8,\"name\":\"Bo\",\"added_later\":true}", User.class));
    }
}
// %% [task] A tolerant, safe reader
// Write `Events.parse(String json)` returning `Event(String id, String type, long amount)`. Unknown
// fields are ignored; a missing `amount` is 0; a missing or blank `id` or `type`, or text that is not
// JSON, throws `IllegalArgumentException`; documents over 1,000 characters are rejected before parsing.
// %% [starter]
import tools.jackson.databind.json.JsonMapper;

record Event(String id, String type, long amount) {}

class Events {
    static Event parse(String json) {
        return JsonMapper.builder().build().readValue(json, Event.class);
    }
}
// %% [hint]
// `mapper.readTree(json)` gives a `JsonNode`; use `node.path("amount").asLong(0)` and `node.path("id").asString("")`.
// %% [solution]
import tools.jackson.core.JacksonException;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

record Event(String id, String type, long amount) {}

class Events {
    private static final JsonMapper MAPPER = JsonMapper.builder().build();

    static Event parse(String json) {
        if (json.length() > 1000) throw new IllegalArgumentException("document too large");
        JsonNode node;
        try {
            node = MAPPER.readTree(json);
        } catch (JacksonException e) {
            throw new IllegalArgumentException("not JSON", e);
        }
        var id = node.path("id").asString("");
        var type = node.path("type").asString("");
        if (id.isBlank() || type.isBlank()) throw new IllegalArgumentException("id and type are required");
        return new Event(id, type, node.path("amount").asLong(0));
    }
}
// %% [check]
class Check {
    static boolean rejects(String json) {
        try {
            Events.parse(json);
            return false;
        } catch (IllegalArgumentException e) {
            return true;
        }
    }

    public static void main(String[] args) {
        Expect.equal(new Event("e1", "pay", 5), Events.parse("{\"id\":\"e1\",\"type\":\"pay\",\"amount\":5,\"new\":{}}"), "ignore unknown fields");
        Expect.equal(0L, Events.parse("{\"id\":\"e1\",\"type\":\"pay\"}").amount(), "default amount");
        Expect.that(rejects("{\"type\":\"pay\"}"), "id is required");
        Expect.that(rejects("{\"id\":\" \",\"type\":\"pay\"}"), "blank id");
        Expect.that(rejects("{oops"), "malformed input");
        Expect.that(rejects("{\"id\":\"e1\",\"type\":\"pay\",\"pad\":\"" + "x".repeat(2000) + "\"}"), "size limit");
    }
}
