using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Text;
using Xunit;

namespace JtlDemo.E2ETests;

/// The running service under test.
///
/// By default the suite starts the built JtlDemo.Rest.Host itself, as a separate process
/// that inherits this process's environment. Set E2E_BASE_URL to test something that is
/// already running, such as the container.
public sealed class ServiceTarget : IAsyncLifetime
{
    private static readonly TimeSpan StartupTimeout = TimeSpan.FromSeconds(30);

    private static readonly string? ExternalUrl = Setting("E2E_BASE_URL");

    private readonly StringBuilder _output = new();
    private Process? _process;

    /// True when the tests started the host, so it runs on this machine as this user.
    public static bool IsLocalProcess => ExternalUrl is null;

    /// Which module set to expect. A host started here runs on this OS; an external one is
    /// assumed to be the Linux image unless E2E_TARGET says otherwise.
    public static bool IsWindows { get; } = Setting("E2E_TARGET")?.ToLowerInvariant() switch
    {
        "windows" => true,
        "linux" => false,
        null => IsLocalProcess && OperatingSystem.IsWindows(),
        var other => throw new InvalidOperationException($"E2E_TARGET must be 'windows' or 'linux', not '{other}'."),
    };

    public HttpClient Client { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        var baseUrl = ExternalUrl ?? $"http://127.0.0.1:{FreePort()}";
        Client = new HttpClient { BaseAddress = new Uri(baseUrl), Timeout = TimeSpan.FromSeconds(10) };

        if (IsLocalProcess)
        {
            _process = StartHost(baseUrl);
        }

        await WaitUntilItAnswers();
    }

    public async Task DisposeAsync()
    {
        Client.Dispose();

        if (_process is not null)
        {
            if (!_process.HasExited)
            {
                _process.Kill(entireProcessTree: true);
                await _process.WaitForExitAsync();
            }

            _process.Dispose();
        }
    }

    private Process StartHost(string url)
    {
        var assembly = typeof(ServiceTarget).Assembly
            .GetCustomAttributes<AssemblyMetadataAttribute>()
            .Single(a => a.Key == "HostAssembly").Value!;

        var start = new ProcessStartInfo(Environment.GetEnvironmentVariable("DOTNET_HOST_PATH") ?? "dotnet", [assembly])
        {
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
        };
        start.Environment["ASPNETCORE_URLS"] = url;
        start.Environment.TryAdd("ConnectionStrings__Wawi", "Server=e2e");

        var process = new Process { StartInfo = start };
        process.OutputDataReceived += (_, e) => Capture(e.Data);
        process.ErrorDataReceived += (_, e) => Capture(e.Data);
        process.Start();
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
        return process;
    }

    /// Any HTTP response ends the wait: whether it is the right one is for the tests to say.
    private async Task WaitUntilItAnswers()
    {
        var waited = Stopwatch.StartNew();
        while (true)
        {
            if (_process is { HasExited: true })
            {
                await _process.WaitForExitAsync(); // flushes the captured output
                throw new InvalidOperationException(
                    $"The host exited with code {_process.ExitCode} instead of starting. Its output:\n{Output()}");
            }

            try
            {
                using var response = await Client.GetAsync("/healthz");
                return;
            }
            catch (Exception e) when (e is HttpRequestException or TaskCanceledException)
            {
                if (waited.Elapsed > StartupTimeout)
                {
                    throw new TimeoutException(
                        $"Nothing answered at {Client.BaseAddress} within {StartupTimeout.TotalSeconds:0}s. Host output:\n{Output()}", e);
                }
            }

            await Task.Delay(100);
        }
    }

    private void Capture(string? line)
    {
        lock (_output)
        {
            _output.AppendLine(line);
        }
    }

    private string Output()
    {
        lock (_output)
        {
            return _output.ToString().Trim();
        }
    }

    private static string? Setting(string name) =>
        Environment.GetEnvironmentVariable(name) is { Length: > 0 } value ? value : null;

    private static int FreePort()
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        return ((IPEndPoint)listener.LocalEndpoint).Port;
    }
}
