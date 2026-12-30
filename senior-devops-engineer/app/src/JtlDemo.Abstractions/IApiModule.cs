using Microsoft.AspNetCore.Routing;

namespace JtlDemo.Abstractions;

public interface IApiModule
{
    string Name { get; }

    void MapEndpoints(IEndpointRouteBuilder endpoints);
}
