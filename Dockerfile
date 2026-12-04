# syntax=docker/dockerfile:1
# Multi-stage build for NextContribution NCT-A01 local pilot.

FROM maven:3.10.2-eclipse-temurin-25-noble@sha256:683ef25a79a554853a86074418a2c9873edf9feebfca6d305baaddce3f22d42a AS build
WORKDIR /workspace
COPY pom.xml ./
COPY src src
RUN --mount=type=cache,target=/root/.m2/repository mvn -B -ntp verify

FROM eclipse-temurin:25.0.5.1_2-jre-noble@sha256:22979b66470fe2b26bfe2716793388ddcc131cc6965772f1d0383c8154138fdd AS runtime
RUN groupadd --gid 10003 nextcontrib && \
    useradd --uid 10003 --gid 10003 --create-home --shell /usr/sbin/nologin nextcontrib && \
    apt-get update && apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build --chown=nextcontrib:nextcontrib /workspace/target/nextcontribution-service-*.jar /app/nextcontribution-service.jar
USER nextcontrib
EXPOSE 8211
ENV SERVER_ADDRESS=0.0.0.0
ENV SERVER_PORT=8211
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=6 \
    CMD curl -fsS http://127.0.0.1:${SERVER_PORT}/actuator/health || exit 1
ENTRYPOINT ["java", "-jar", "/app/nextcontribution-service.jar"]

