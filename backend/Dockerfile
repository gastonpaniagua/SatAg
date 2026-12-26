FROM eclipse-temurin:21-jdk AS compilacion
WORKDIR /app
COPY .mvn .mvn
COPY mvnw pom.xml ./
RUN sh mvnw -B -ntp dependency:go-offline
COPY src src
# Los tests no corren acá: necesitan Docker (Testcontainers) y ya los corre la CI.
RUN sh mvnw -B -ntp package -DskipTests

FROM eclipse-temurin:21-jre
RUN useradd --create-home satag
USER satag
COPY --from=compilacion /app/target/backend-*.jar /app/satag.jar
EXPOSE 8081
ENTRYPOINT ["java", "-jar", "/app/satag.jar"]
