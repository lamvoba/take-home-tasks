using JtlDemo.Modules.Windows;
using JtlDemo.Rest.Server;

RestHost.Run(args, [.. ApiModuleCatalog.BuildApiModules(), .. WindowsModuleCatalog.BuildApiModules()]);
