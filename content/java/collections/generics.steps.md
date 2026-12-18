## 1
### Parameter: write once, type safely

Think of a **steel tiffin box with a label slot**. The box itself doesn't care what food goes inside; the label says "dal", "rice" or "sweets", and whoever opens it knows what to expect. Before the labels existed, every tiffin was "a box that holds *something*", and opening one meant guessing, and sometimes getting the wrong dish. **Generics** are the label slot on Java's containers.

The caption: *"`<T> T first(List<T> list)` works for any element type."* The picture shows one box: `List of T (source)`.

### The problem generics solve

Before Java 5 (2004), collections held `Object`:

```java
List names = new ArrayList();
names.add("Asha");
names.add(42);                          // compiles: any Object goes in
String s = (String) names.get(1);       // ClassCastException at run time, far from the mistake
```

Every read needed a cast, and every mistake was discovered **in production**, not at compile time. With generics:

```java
List<String> names = new ArrayList<>();
names.add("Asha");
names.add(42);                          // COMPILE ERROR: int cannot be converted to String
String s = names.get(0);                // no cast needed
```

The compiler checks, and the cast is inserted by the compiler where needed. A whole class of runtime errors becomes a build error.

### Type parameters on classes

```java
public class Box<T> {                    // T is a type parameter: a placeholder for a type
    private T value;
    public Box(T value) { this.value = value; }
    public T get() { return value; }
    public void set(T value) { this.value = value; }
}

Box<String> a = new Box<>("tea");        // T = String
Box<Integer> b = new Box<>(42);          // T = Integer
String s = a.get();                      // the compiler knows it's a String
```

Conventions: `T` (type), `E` (element), `K`, `V` (key, value), `R` (result), `N` (number). The `<>` on the right (the *diamond*) lets the compiler infer type arguments (Java 7+), as `var` does for locals.

Type arguments must be **reference types**: `List<int>` is illegal, use `List<Integer>` (with boxing costs, from the lists lesson).

### Generic methods

```java
public static <T> T first(List<T> list) {         // <T> before the return type declares the parameter
    if (list.isEmpty()) throw new NoSuchElementException();
    return list.get(0);
}

String s = first(List.of("a", "b"));              // T inferred as String
Integer n = first(List.of(1, 2));                  // T inferred as Integer
```

One method serves every element type, and the compiler checks that what you pass in and what you assign out agree. More examples:

```java
static <K, V> Map<V, K> invert(Map<K, V> m) { ... }
static <T> void swap(T[] a, int i, int j) { T t = a[i]; a[i] = a[j]; a[j] = t; }
static <T> List<T> repeat(T x, int n) { return Collections.nCopies(n, x); }
```

### Generic interfaces

```java
public interface Repository<T, ID> {
    Optional<T> findById(ID id);
    List<T> findAll();
    T save(T entity);
}
class OrderRepository implements Repository<Order, Long> { ... }
```

This is the pattern behind Spring Data (`JpaRepository<User, Long>`), `Comparable<T>`, `Function<T, R>`, `Supplier<T>`, `Optional<T>`, `CompletableFuture<T>` and nearly every API you'll meet.

### Why generics matter to design

1. **Type safety:** the compiler catches mismatches
2. **No casts:** cleaner code
3. **Reuse:** one `Cache<K, V>` for everything
4. **Self-documenting:** `Map<UserId, List<Order>>` says what it holds
5. **Better tooling:** auto-complete knows the types

### Common mistakes with the basics

| Mistake | Fix |
|---|---|
| Raw types (`List list = ...`) | Always give type arguments; raw types disable checking and warn |
| `new T()` or `new T[n]` | Illegal (type erased, step 3). Pass a `Supplier<T>`, a `Class<T>` or an `IntFunction<T[]>` |
| `List<Object>` as a parameter for "any list" | Use `List<?>` (step 3) |
| Treating `List<Dog>` as a `List<Animal>` | Not allowed (invariance, step 3) |
| Using `instanceof List<String>` | Not allowed (erasure); use `instanceof List<?>` |
| Static fields of type `T` | Not allowed: statics are shared across all instantiations |
| Over-generalising | A method with five type parameters is usually a design smell |

### A worked example: a tiny typed cache

```java
public class Cache<K, V> {
    private final Map<K, V> map = new HashMap<>();
    private final Function<K, V> loader;

    public Cache(Function<K, V> loader) { this.loader = loader; }

    public V get(K key) { return map.computeIfAbsent(key, loader); }
}

Cache<Long, User> users = new Cache<>(id -> repository.load(id));
User u = users.get(7L);                          // typed: User, no cast
users.get("seven");                              // COMPILE ERROR: String is not Long
```

One implementation, checked for each use.

### Reading the diagram

One box: `List of T (source)`. **`T` is a blank to be filled in at the use site: what the source says is "a list of something", and each caller supplies the something.** Say what the compiler would do with `String s = first(List.of(1, 2));`.

### What an interviewer will push on

*"What are generics for?"* "They let classes and methods work over many types while the compiler checks type safety: no unchecked casts, and mismatches such as putting an Integer into a `List<String>` fail at compile time instead of throwing `ClassCastException` at run time."

*"Why can't you use primitives as type arguments?"* "Type arguments must be reference types because generics are implemented by erasure to `Object`; so `List<Integer>` uses boxed values, with the memory and boxing costs that implies."

> **New words**
> - **Generics:** types and methods parameterised by types.
> - **Type parameter:** a placeholder such as `T`.
> - **Type argument:** the actual type supplied (`String`).
> - **Diamond (`<>`):** lets the compiler infer type arguments.
> - **Raw type:** a generic class used without arguments.
> - **Type inference:** the compiler working out type arguments.
> - **Generic method:** a method with its own type parameters.

### Check yourself

**1. What does `names.add(42)` on a `List<String>` do?**
It fails to compile.

**2. Why is `List<int>` not allowed?**
Type arguments must be reference types; use `List<Integer>` (boxed).

## 2
### Bounds: what T can do

A bare `T` is an unknown type: you can store it and pass it around, but you can't *do* anything with it beyond `Object`'s methods. The caption: *"`<T extends Comparable<? super T>>` lets you compare elements."* The picture adds `javac (checks and casts)` and `List (erased at run time)`.

### Upper bounds

```java
static <T> T max(List<T> list) {
    T best = list.get(0);
    for (T x : list) if (x.compareTo(best) > 0) best = x;       // COMPILE ERROR: T has no compareTo
    return best;
}
```

The compiler only knows that `T` is some `Object`. Add a **bound**:

```java
static <T extends Comparable<T>> T max(List<T> list) {
    T best = list.get(0);
    for (T x : list) if (x.compareTo(best) > 0) best = x;       // fine: T is guaranteed to be Comparable
    return best;
}

max(List.of(3, 9, 4));          // 9    (Integer implements Comparable<Integer>)
max(List.of("b", "z", "a"));    // "z"
max(List.of(new Object()));     // COMPILE ERROR: Object is not Comparable
```

`T extends X` means "T must be X or a subtype of X" (for both classes and interfaces). Multiple bounds use `&`: `<T extends Number & Comparable<T>>`. The bounded type gains X's methods and the compiler rejects unsuitable arguments up front.

### Why `Comparable<? super T>`

The caption's signature has a twist:

```java
static <T extends Comparable<? super T>> void sort(List<T> list) { ... }       // how Collections.sort is declared
```

Consider:

```java
class Animal implements Comparable<Animal> { ... compareTo(Animal) ... }
class Dog extends Animal { }
List<Dog> dogs = ...;
Collections.sort(dogs);
```

`Dog` is *not* `Comparable<Dog>`; it inherits `Comparable<Animal>`. With a strict `<T extends Comparable<T>>`, `Collections.sort(dogs)` would be rejected. The wildcard `? super T` says "comparable to **T or any supertype of T**", which accepts `Dog` (comparable to `Animal`, a supertype). That is the **PECS** rule in action (below).

### Wildcards: `?`

A **wildcard** stands for "some unknown type" at a use site:

| Syntax | Meaning | You can... |
|---|---|---|
| `List<?>` | A list of unknown element type | Read as `Object`; add only `null` |
| `List<? extends Number>` | A list of Number *or a subtype* (upper-bounded) | **Read** as `Number`; can't add (except null) |
| `List<? super Integer>` | A list of Integer *or a supertype* (lower-bounded) | **Add** Integers; reads give only `Object` |

### Why generics are invariant

```java
List<Dog> dogs = new ArrayList<>();
List<Animal> animals = dogs;            // COMPILE ERROR, deliberately
```

If this were allowed: `animals.add(new Cat())` would put a cat into a list of dogs, and a later `dogs.get(0)` would blow up. So `List<Dog>` is **not** a subtype of `List<Animal>` even though `Dog` is a subtype of `Animal` (generics are **invariant**). Arrays, in contrast, are *covariant* (`Dog[]` is an `Animal[]`), which is why `ArrayStoreException` exists.

Wildcards express the safe variance:

```java
double sum(List<? extends Number> numbers) {         // accepts List<Integer>, List<Double>, ...
    double total = 0;
    for (Number n : numbers) total += n.doubleValue();   // reading as Number is safe
    return total;
}
sum(List.of(1, 2, 3));        // OK
sum(List.of(1.5, 2.5));       // OK
// numbers.add(1) inside: COMPILE ERROR (we don't know it's not a List<Double>)

void fill(List<? super Integer> sink) {              // accepts List<Integer>, List<Number>, List<Object>
    for (int i = 0; i < 5; i++) sink.add(i);          // writing Integers is safe
}
```

### PECS: Producer Extends, Consumer Super

Joshua Bloch's mnemonic:

- If the parameter **produces** values you read (a source): `? extends T`
- If it **consumes** values you write (a sink): `? super T`
- If it does both: use an exact `T`

```java
// copy from a producer of T into a consumer of T  (this is Collections.copy's shape)
static <T> void copy(List<? super T> dest, List<? extends T> src) {
    for (T x : src) dest.add(x);
}
copy(new ArrayList<Number>(), List.of(1, 2, 3));        // Integers copied into a list of Number
```

`Comparator<? super T>` in `sort(List<T>, Comparator<? super T>)` is PECS: a comparator that can compare `Animal`s can sort a list of `Dog`s.

### Generic methods with bounds in real APIs

```java
public static <T extends Comparable<? super T>> void sort(List<T> list)
public static <T> void sort(List<T> list, Comparator<? super T> c)
public static <T, R> List<R> map(List<? extends T> in, Function<? super T, ? extends R> f)
```

The last one is how `Stream.map` is declared: `<R> Stream<R> map(Function<? super T, ? extends R> mapper)`. The signature looks fierce, but is PECS applied: the function **consumes** T (super) and **produces** R (extends).

### Bounded types in your own code

```java
public class Stats<N extends Number> {
    private final List<N> values;
    public Stats(List<N> values) { this.values = List.copyOf(values); }
    public double mean() { return values.stream().mapToDouble(Number::doubleValue).average().orElse(0); }
}
new Stats<>(List.of(1, 2, 3)).mean();            // 2.0
new Stats<>(List.of("a"));                       // COMPILE ERROR
```

### Recursive bounds

`<T extends Comparable<T>>` refers to `T` in its own bound: "T is comparable to itself". It appears in **fluent builders** (`<B extends Builder<B>>`) and enums (`Enum<E extends Enum<E>>`), so methods like `Enum.compareTo(E)` can only compare constants of the same enum.

### Practical advice

1. Use wildcards in **parameter types** for flexibility, and avoid them in return types (callers must then handle wildcards)
2. If a method both reads and writes a collection, use a named type parameter, not a wildcard
3. If a wildcard code gets confusing, introduce a helper generic method (the "wildcard capture" trick)
4. Don't over-engineer: for application code, simple `<T>` and `List<? extends X>` cover 95%

### Reading the diagram

Three boxes: `List of T (source)`, `javac (checks and casts)` and `List (erased at run time)`. **The middle box is where bounds are enforced: it checks that each T satisfies its `extends` clause and places casts for what you read out.** Say which bound lets `max` call `compareTo`.

### What an interviewer will push on

*"What does `<T extends Comparable<? super T>>` mean?"* "T must be comparable to itself or to one of its supertypes. The `super` lets a subclass like `Dog`, which inherits `Comparable<Animal>`, be sorted. It's the PECS rule: the comparable consumes T."

*"What is PECS?"* "Producer extends, consumer super: when a parameter only produces values for me to read, I use `? extends T`; when it only consumes values I write, I use `? super T`. It makes APIs accept the widest sensible set of arguments while staying type-safe."

> **New words**
> - **Upper bound (`extends`):** restricts T to a type or its subtypes.
> - **Lower bound (`super`):** accepts a type or its supertypes.
> - **Wildcard (`?`):** an unknown type at a use site.
> - **Invariance:** `List<Dog>` is not a `List<Animal>`.
> - **Covariance:** `Dog[]` is an `Animal[]`.
> - **PECS:** Producer Extends, Consumer Super.
> - **Recursive bound:** `T extends Comparable<T>`.
> - **Wildcard capture:** naming an unknown type with a helper method.

### Check yourself

**1. Why can't you add an element to a `List<? extends Number>`?**
The real list might be a `List<Double>` or `List<Integer>`, so the compiler can't know which element type is safe to add.

**2. Which wildcard fits a method that only writes Integers into a list?**
`List<? super Integer>`.

## 3
### Erasure: gone at run time

The last twist. The caption: *"The JVM sees raw types; casts are inserted by the compiler."* The picture's last box: `wildcard (extends or super)`, the use-site tool for the limits that erasure creates.

### What erasure means

Generics exist **only at compile time**. After type checking, the compiler **erases** type parameters:

- `T` becomes its bound (or `Object` if unbounded)
- `List<String>` becomes `List`
- The compiler inserts **casts** where you read values

```java
// what you write
List<String> names = new ArrayList<>();
names.add("Asha");
String s = names.get(0);

// roughly what the JVM runs
List names = new ArrayList();
names.add("Asha");
String s = (String) names.get(0);        // cast inserted by javac
```

Why? **Backward compatibility**: generics arrived in Java 5, and old code and libraries (compiled without generics) had to keep working with the new. The design (**erasure**) means no new run-time machinery, no extra memory per list, and old and new code interoperate. (C# chose *reified* generics, which keep the types at run time, at the price of an incompatible break.)

### Consequences you must know

```java
List<String> a = new ArrayList<>();
List<Integer> b = new ArrayList<>();
a.getClass() == b.getClass();            // true: both are ArrayList at run time

if (obj instanceof List<String>) {}      // COMPILE ERROR: type arguments are not available at run time
if (obj instanceof List<?> l) {}         // OK

T t = new T();                           // COMPILE ERROR
T[] arr = new T[10];                     // COMPILE ERROR: generic array creation
static T instance;                       // COMPILE ERROR
catch (MyException<String> e)            // COMPILE ERROR: generic exceptions not allowed
```

Workarounds:

```java
class Factory<T> {
    private final Supplier<T> maker;
    Factory(Supplier<T> maker) { this.maker = maker; }
    T create() { return maker.get(); }             // instead of new T()
}
Factory<Order> f = new Factory<>(Order::new);

<T> T[] toArray(List<T> l, IntFunction<T[]> gen) { return l.toArray(gen.apply(0)); }   // instead of new T[n]
// call: toArray(names, String[]::new)

<T> T parse(String json, Class<T> type) { return mapper.readValue(json, type); }       // "type token"
```

A **type token** (`Class<T>`) carries the type into run time. Frameworks like Jackson use `TypeReference<List<Order>>` (an anonymous subclass trick that records the generic superclass signature, which *is* kept in class metadata) to read generic types:

```java
List<Order> orders = mapper.readValue(json, new TypeReference<List<Order>>() {});
```

Without the `TypeReference`, Jackson would see only `List` and deserialise elements as maps. This is the standard "why does my generic deserialisation give LinkedHashMaps?" bug.

### Heap pollution and unchecked warnings

Because the JVM doesn't check type arguments, you can sneak a wrong object in through a raw type or an unchecked cast:

```java
List<String> strings = new ArrayList<>();
List raw = strings;                     // warning: raw type
raw.add(42);                             // allowed at run time!
String s = strings.get(0);               // ClassCastException here, far from the real mistake
```

This is **heap pollution**: a `List<String>` that contains an Integer. The compiler's **unchecked warnings** exist to flag where this might occur. Treat them seriously: fix them or, if you've proven safety, suppress narrowly with `@SuppressWarnings("unchecked")` on the smallest scope and a comment.

### Varargs and generics

`static <T> List<T> listOf(T... items)` creates a generic array behind the scenes, causing a "possible heap pollution" warning. `@SafeVarargs` (on final/static/private methods) asserts you don't misuse it; `List.of` and `Arrays.asList` do this.

### Bridge methods

When a generic class is extended with a concrete type:

```java
class Name implements Comparable<Name> {
    public int compareTo(Name other) { ... }              // what you write
}
// the compiler also generates:  public int compareTo(Object o) { return compareTo((Name) o); }   // "bridge method"
```

The bridge preserves polymorphism after erasure. It occasionally appears in stack traces and reflection output (`isBridge()`).

### Reflection can recover some information

Generic information in **declarations** (field types, method signatures, superclass declarations) is kept in class-file metadata:

```java
Field f = Order.class.getDeclaredField("items");
Type t = f.getGenericType();                      // java.util.List<java.lang.String>
```

but not for **local variables and instances**. That's why `TypeReference` works (the anonymous subclass's `extends TypeReference<...>` is a declaration).

### Primitives and performance

Erased generics store references: `List<Integer>` holds boxed `Integer`s. Project **Valhalla** aims to let generics specialise over primitives and value classes (`List<int>`) in future Java versions; until then, use specialised types for hot, large numeric data: `IntStream`, `int[]`, `OptionalInt`, `Int2IntOpenHashMap` (fastutil).

### Wildcards versus type parameters: choosing

| You want... | Use |
|---|---|
| A method that reads from a list of any Number subtype | `List<? extends Number>` |
| A method that fills a list with Integers | `List<? super Integer>` |
| The same type in the parameters and the result (`T first(List<T>)`) | A named type parameter `<T>` |
| A relationship between two parameters (`copy(List<T>, List<T>)`) | A named `<T>` |
| A type that never matters (`size(Collection<?>)`) | `?` |
| Returning a list the caller will read and write | `List<T>` (not a wildcard) |

### Everyday guidelines

- Prefer **generic methods** over casting
- Prefer `List<T>` to `T[]`: arrays are covariant and reified, generics invariant and erased; mixing them (generic arrays) fights both
- **Don't expose raw types** in APIs
- Use **`var`** to avoid repeating long generic types in local code, but keep explicit types in API signatures
- Beware `Class<?>`, `Object[]` and reflection returning raw types
- When designing a generic class, ask what the minimum bound is

### The whole answer, in one minute

> "Generics let one class or method work over many types while the compiler checks type safety and inserts the casts: `List<String>` can't receive an Integer, and a generic method like `first` is written once. Bounds say what a type parameter can do: `T extends Comparable<? super T>` lets me compare elements, including subclasses of a comparable parent. Generics are invariant, so `List<Dog>` isn't a `List<Animal>`; wildcards restore flexibility safely, following PECS: `? extends` for producers I read from, `? super` for consumers I write to. All this is erased at compile time: the JVM sees raw types, so I can't use `new T()`, `instanceof List<String>` or generic arrays, and I pass a `Supplier` or `Class` token instead; unchecked warnings point to places where heap pollution could cause a late `ClassCastException`."

### Reading the diagram

Four boxes: `List of T (source)`, `javac (checks and casts)`, `List (erased at run time)` and `wildcard (extends or super)`. **Everything to the left of the erased box is compile time, with full type information; the JVM only sees what is to its right.** Say which of the restrictions above follows from the third box.

### What an interviewer will push on

*"What is type erasure?"* "The compiler checks generics and then removes the type arguments, replacing type parameters with their bounds or Object and inserting casts, so at run time a `List<String>` and `List<Integer>` are the same class. It kept old code compatible, but it means no `new T()`, no `instanceof List<String>`, and no generic arrays."

*"Why does Jackson give me LinkedHashMaps instead of my class in a List?"* "Because the element type is erased at run time, so Jackson sees only `List`. I pass a `TypeReference<List<Order>>`, an anonymous subclass whose generic superclass is kept in metadata, so it knows the element type."

> **New words**
> - **Type erasure:** removing type arguments after compile-time checking.
> - **Reified generics:** generics kept at run time (C#).
> - **Heap pollution:** an object of the wrong type inside a generic collection.
> - **Unchecked warning:** the compiler can't verify a cast's safety.
> - **Type token (`Class<T>`):** passes a type into run time.
> - **`TypeReference`:** Jackson's trick to capture generic types.
> - **Bridge method:** compiler-generated method preserving polymorphism.
> - **`@SafeVarargs`:** asserts a generic varargs method is safe.

### Check yourself

**1. What is the run-time type of both `new ArrayList<String>()` and `new ArrayList<Integer>()`?**
`ArrayList`; the type arguments are erased.

**2. How do you create an instance of `T` inside a generic class?**
Pass a `Supplier<T>` (or a `Class<T>` token) and call it, since `new T()` is not allowed.
