using System.Buffers.Binary;
using System.Diagnostics;
using System.Net;
using System.Text.Json;
using System.Text.Json.Nodes;
using Xunit;

namespace JtlDemo.E2ETests;

public sealed class EndpointTests(ServiceTarget target) : IClassFixture<ServiceTarget>
{
    [Fact]
    public Task Healthz_reports_ok() =>
        AssertJson("/healthz", """{ "status": "ok" }""");

    [Fact]
    public Task Config_reports_a_connection_string_without_exposing_it() =>
        AssertJson("/api/_config", """{ "configured": true }""");

    [Fact]
    public Task Items_returns_every_item() =>
        AssertJson("/api/items", """
            [
              { "id": 1, "name": "Widget" },
              { "id": 2, "name": "Gadget" },
              { "id": 3, "name": "Sprocket" }
            ]
            """);

    [Fact]
    public Task Customers_returns_every_customer() =>
        AssertJson("/api/customers", """
            [
              { "id": 1, "name": "Contoso" },
              { "id": 2, "name": "Fabrikam" }
            ]
            """);

    [Fact]
    public Task Stats_returns_the_value() =>
        AssertJson("/api/stats", """{ "value": 42 }""");

    [WindowsTargetFact]
    public async Task Document_preview_is_a_png_of_the_requested_document()
    {
        var first = await GetPreview(1);
        var second = await GetPreview(2);

        Assert.False(first.AsSpan().SequenceEqual(second), "Documents 1 and 2 have identical previews.");
    }

    [WindowsTargetFact]
    public async Task Document_preview_rejects_an_id_that_is_not_a_number()
    {
        using var response = await target.Client.GetAsync("/api/documents/abc/preview");

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    }

    [WindowsTargetFact]
    public async Task Printers_returns_the_installed_printers()
    {
        var body = await GetOk("/api/printers", "application/json");
        var printers = JsonSerializer.Deserialize<string[]>(body)!;

        Assert.All(printers, name => Assert.False(string.IsNullOrWhiteSpace(name)));

        if (ServiceTarget.IsLocalProcess)
        {
            Assert.Equal((await InstalledPrinters()).Order(), printers.Order());
        }
    }

    [LinuxTargetTheory]
    [InlineData("/api/documents/1/preview")]
    [InlineData("/api/printers")]
    public async Task Windows_only_endpoints_are_not_served_on_linux(string path)
    {
        using var response = await target.Client.GetAsync(path);

        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    }

    private async Task AssertJson(string path, string expected)
    {
        var body = await GetOk(path, "application/json");

        Assert.True(
            JsonNode.DeepEquals(JsonNode.Parse(expected), JsonNode.Parse(body)),
            $"GET {path} returned the wrong data.\nExpected: {expected}\nActual:   {Text(body)}");
    }

    private async Task<byte[]> GetPreview(int id)
    {
        var png = await GetOk($"/api/documents/{id}/preview", "image/png");

        Assert.True(png.Length > 45, $"{png.Length} bytes is too short for a PNG.");
        Assert.Equal("89504E470D0A1A0A", Convert.ToHexString(png, 0, 8));
        Assert.Equal(240, BinaryPrimitives.ReadInt32BigEndian(png.AsSpan(16)));
        Assert.Equal(60, BinaryPrimitives.ReadInt32BigEndian(png.AsSpan(20)));
        Assert.Equal("IEND", Text(png[^8..^4]));
        return png;
    }

    private async Task<byte[]> GetOk(string path, string mediaType)
    {
        using var response = await target.Client.GetAsync(path);
        var body = await response.Content.ReadAsByteArrayAsync();

        Assert.True(
            response.StatusCode == HttpStatusCode.OK && response.Content.Headers.ContentType?.MediaType == mediaType,
            $"GET {path}: expected 200 {mediaType}, got {(int)response.StatusCode} {response.Content.Headers.ContentType}\n{Text(body)}");
        return body;
    }

    private static async Task<string[]> InstalledPrinters()
    {
        const string script = "[Console]::OutputEncoding = [Text.Encoding]::UTF8; (Get-CimInstance Win32_Printer).Name";
        using var process = Process.Start(new ProcessStartInfo("powershell", ["-NoProfile", "-Command", script])
        {
            RedirectStandardOutput = true,
            StandardOutputEncoding = System.Text.Encoding.UTF8,
        })!;
        var output = await process.StandardOutput.ReadToEndAsync();
        await process.WaitForExitAsync();

        Assert.Equal(0, process.ExitCode);
        return output.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
    }

    private static string Text(byte[] body) => System.Text.Encoding.UTF8.GetString(body);
}
