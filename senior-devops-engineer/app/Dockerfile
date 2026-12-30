FROM mcr.microsoft.com/dotnet/sdk:8.0.428-alpine3.24@sha256:4f4992f8f302150e4adb5e78c324731e968493a30c0638985ba29cb42a858cd6 AS build
WORKDIR /src
COPY src/ .
RUN dotnet publish JtlDemo.Rest.Host.Linux -c Release -o /out

FROM mcr.microsoft.com/dotnet/aspnet:8.0.34-alpine3.24@sha256:862a092806bace0c5219879fdbc42da770ac4975a35499ecadc9ede79a21d244
WORKDIR /app
COPY --from=build /out .
USER $APP_UID
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD ["wget", "-qO", "/dev/null", "http://127.0.0.1:8080/healthz"]
ENTRYPOINT ["dotnet", "JtlDemo.Rest.Host.Linux.dll"]
