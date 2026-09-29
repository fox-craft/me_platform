# =========================
# Build Stage
# =========================
FROM maven:3.9.9-eclipse-temurin-21 AS build

WORKDIR /build

# ---- 1. Copy only dependency files (cache layer) ----
COPY pom.xml ./
COPY .mvn .mvn
COPY mvnw ./

RUN chmod +x mvnw

# Cache maven dependencies
RUN ./mvnw -B -q -e -DskipTests dependency:go-offline dependency:resolve-plugins

# ---- 2. Copy source code AFTER deps ----
COPY src src

# Compile (NO CLEAN)
RUN ./mvnw -B -q -DskipTests package

# =========================
# Runtime Stage
# =========================
FROM eclipse-temurin:21-jre-jammy

WORKDIR /app

# Copy jar only
COPY --from=build /build/target/*.jar app.jar
# COPY --from=build /build/target/api-0.0.1-SNAPSHOT.jar /app/app.jar

EXPOSE 5001

# Non-root user
RUN useradd -r spring
USER spring

# Container-aware JVM
ENTRYPOINT ["java","-XX:+UseContainerSupport","-XX:MaxRAMPercentage=75.0","-jar","/app/app.jar"]