using JtlDemo.Abstractions;

namespace JtlDemo.Modules.Windows;

public static class WindowsModuleCatalog
{
    public static IReadOnlyList<IApiModule> BuildApiModules() =>
    [
        new DocumentExportModule(),
        new PrinterModule(),
    ];
}
