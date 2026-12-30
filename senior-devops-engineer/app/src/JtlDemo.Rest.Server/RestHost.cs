using JtlDemo.Abstractions;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Configuration;

namespace JtlDemo.Rest.Server;

public static class RestHost
{
    public static void Run(string[] args, IEnumerable<IApiModule> modules)
    {
        var builder = WebApplication.CreateBuilder(args);
        var connectionString = builder.Configuration.GetConnectionString("Wawi")
            ?? throw new InvalidOperationException("Missing connection string: set ConnectionStrings__Wawi");

        var app = builder.Build();
        app.MapGet("/healthz", () => Results.Ok(new { status = "ok" }));
        app.MapGet("/api/_config", () => Results.Ok(new { configured = connectionString.Length > 0 }));

        foreach (var module in modules)
        {
            module.MapEndpoints(app);
        }

        app.Run();
    }
}
