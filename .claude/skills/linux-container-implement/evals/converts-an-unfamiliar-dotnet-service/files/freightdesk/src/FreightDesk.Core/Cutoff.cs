namespace FreightDesk.Core;

public static class Cutoff
{
    public static (DateTime Local, bool Open) At(DateTimeOffset utc)
    {
        var zone = TimeZoneInfo.FindSystemTimeZoneById("W. Europe Standard Time");
        var local = TimeZoneInfo.ConvertTime(utc, zone).DateTime;
        return (local, local.Hour < 16);
    }
}
