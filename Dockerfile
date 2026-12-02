# syntax=docker/dockerfile:1
# Multi-stage build for NextContribution NCT-A01 local pilot.

FROM maven:3.9.9-eclipse-temurin-21-noble@sha256:2fa8b35172589aafa259fe953f4829859169bb0516f28f2b5a027c7c52017bee AS build
WORKDIR /workspace
COPY pom.xml ./
COPY src src
RUN --mount=type=cache,target=/root/.m2/repository mvn -B -ntp verify

FROM eclipse-temurin:21-jre-noble@sha256:5112224de7021c323cbd1ba750c49c4366525aaa91d0b24ce8fe8708f78e4600 AS runtime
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
