using System.Globalization;

namespace FreightDesk.Core;

public static class Rates
{
    private static readonly CultureInfo PriceList = CultureInfo.GetCultureInfo("de-DE");

    public static string PriceFor(int kg) => (5m + 2.5m * kg).ToString("C", PriceList);
}
