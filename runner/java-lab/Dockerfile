# Sandbox image for the Java labs: the JDK plus Spring Boot, H2 and test libraries in /opt/libs,
# because lab containers run with no network. Built by `./nexus runtimes`.
FROM maven:3.9-eclipse-temurin-21 AS libs
WORKDIR /build
COPY pom.xml .
RUN mvn -q -B dependency:copy-dependencies -DoutputDirectory=/libs -DincludeScope=runtime

FROM eclipse-temurin:21-jdk
COPY --from=libs /libs /opt/libs
# Spring Boot configures whatever it finds on the classpath, so security and database jars live
# apart and are added only for labs that use them (see java_program in services/api/nexus/labs.py).
RUN mkdir -p /opt/security /opt/data \
 && mv /opt/libs/spring-security* /opt/libs/spring-boot-security* /opt/libs/spring-boot-starter-security* /opt/security/ \
 && cd /opt/libs && mv h2-* HikariCP-* hibernate-* jakarta.persistence* spring-data-* spring-orm-* spring-jdbc-* \
      spring-boot-jdbc* spring-boot-jpa* spring-boot-hibernate* spring-boot-data-* \
      spring-boot-starter-data-jpa* spring-boot-starter-jdbc* /opt/data/ \
 && mv /opt/data/hibernate-validator* /opt/libs/
