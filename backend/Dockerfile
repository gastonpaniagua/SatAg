FROM eclipse-temurin:21-jdk AS compilacion
WORKDIR /app
COPY .mvn .mvn
COPY mvnw pom.xml ./
RUN sh mvnw -B -ntp dependency:go-offline
COPY src src
# Los tests no corren acá: necesitan Docker (Testcontainers) y ya los corre la CI.
RUN sh mvnw -B -ntp package -DskipTests
RUN java -Djarmode=tools -jar target/backend-*.jar extract --destination extraido && mv extraido/backend-*.jar extraido/satag.jar

FROM eclipse-temurin:21-jre
RUN useradd --create-home satag && install -d -o satag /app
USER satag
WORKDIR /app
COPY --from=compilacion /app/extraido ./
# Arranque más rápido (CDS): la aplicación se prepara una vez, sin conectarse a ninguna base, y las clases ya
# cargadas quedan en satag.jsa. Medido con 0,1 CPU: de 249 a 151 segundos. Si el archivo no sirviera, Java lo ignora.
RUN java -XX:ArchiveClassesAtExit=satag.jsa -XX:+UseSerialGC -Dspring.context.exit=onRefresh \
    -Dspring.datasource.url=jdbc:postgresql://sin-base/satag -Dspring.flyway.enabled=false \
    -Dspring.jpa.hibernate.ddl-auto=none -Dspring.jpa.database-platform=org.hibernate.dialect.PostgreSQLDialect \
    -Dspring.jpa.properties.hibernate.boot.allow_jdbc_metadata_access=false \
    -Xlog:cds=error -Xlog:cds+dynamic=error -jar satag.jar && test -s satag.jsa
EXPOSE 8081
ENTRYPOINT ["java", "-XX:SharedArchiveFile=satag.jsa", "-jar", "satag.jar"]
