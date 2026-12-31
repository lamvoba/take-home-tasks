namespace FreightDesk.Core;

public record Carrier(string Code, string Name);

public static class Carriers
{
    public static IReadOnlyList<Carrier> Load(string root) =>
        File.ReadAllLines(root + @"\Data\Carriers.csv")
            .Skip(1)
            .Select(line => line.Split(';'))
            .Select(cells => new Carrier(cells[0], cells[1]))
            .ToList();
}
