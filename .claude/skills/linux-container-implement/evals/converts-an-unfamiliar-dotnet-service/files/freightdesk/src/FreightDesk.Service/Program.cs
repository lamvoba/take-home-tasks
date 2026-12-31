using FreightDesk.Core;
using FreightDesk.Service;

var builder = WebApplication.CreateBuilder(new WebApplicationOptions
{
    Args = args,
    ContentRootPath = AppContext.BaseDirectory,
});
builder.Host.UseWindowsService(options => options.ServiceName = "FreightDesk");
builder.WebHost.UseUrls("http://localhost:5080");

var token = TokenStore.Read(@"C:\ProgramData\FreightDesk\token.bin");
var app = builder.Build();

app.MapGet("/health", () => Results.Ok(new { status = "up", carrierToken = token.Length > 0 }));
app.MapGet("/carriers", () => Carriers.Load(app.Environment.ContentRootPath));
app.MapGet("/rates/{kg:int}", (int kg) => new { kg, price = Rates.PriceFor(kg) });
app.MapGet("/cutoff", (DateTimeOffset utc) =>
{
    var (local, open) = Cutoff.At(utc);
    return new { local = local.ToString("yyyy-MM-ddTHH:mm"), open };
});
app.MapPost("/labels/{id:int}/print", (int id) =>
{
    LabelPrinter.Print("Zebra-Desk", $"^XA^FO50,50^FDParcel {id}^FS^XZ");
    return Results.Accepted();
});

app.Run();
