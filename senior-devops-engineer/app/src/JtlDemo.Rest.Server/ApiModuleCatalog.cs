using JtlDemo.Abstractions;

namespace JtlDemo.Rest.Server;

public static class ApiModuleCatalog
{
    public static IReadOnlyList<IApiModule> BuildApiModules() =>
    [
        new ItemsModule(),
        new CustomersModule(),
        new StatsModule(),
    ];
}
