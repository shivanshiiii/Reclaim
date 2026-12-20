FROM node:22-alpine AS frontend
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
FROM maven:3.9.9-eclipse-temurin-21 AS java-build
WORKDIR /app
COPY pom.xml .
RUN mvn -B dependency:go-offline
COPY src src
COPY --from=frontend /app/dist /app/src/main/resources/static
RUN mvn -B -DskipTests package
FROM eclipse-temurin:21-jre
WORKDIR /app
RUN useradd -r -u 10001 reclaim && mkdir -p /app/data && chown -R reclaim:reclaim /app
COPY --from=java-build /app/target/core-api-1.0.0.jar /app/app.jar
USER reclaim
EXPOSE 8080
ENTRYPOINT ["java","-XX:MaxRAMPercentage=60","-XX:ActiveProcessorCount=2","-jar","/app/app.jar"]
