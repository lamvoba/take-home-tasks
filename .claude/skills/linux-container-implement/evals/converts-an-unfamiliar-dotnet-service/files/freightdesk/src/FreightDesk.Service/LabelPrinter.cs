using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

namespace FreightDesk.Service;

public static class LabelPrinter
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct DocInfo
    {
        public string Name;
        public string? OutputFile;
        public string DataType;
    }

    [DllImport("winspool.drv", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool OpenPrinter(string name, out IntPtr printer, IntPtr defaults);

    [DllImport("winspool.drv", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern int StartDocPrinter(IntPtr printer, int level, ref DocInfo info);

    [DllImport("winspool.drv", SetLastError = true)]
    private static extern bool WritePrinter(IntPtr printer, byte[] data, int length, out int written);

    [DllImport("winspool.drv", SetLastError = true)]
    private static extern bool EndDocPrinter(IntPtr printer);

    [DllImport("winspool.drv", SetLastError = true)]
    private static extern bool ClosePrinter(IntPtr printer);

    public static void Print(string printerName, string zpl)
    {
        if (!OpenPrinter(printerName, out var printer, IntPtr.Zero))
        {
            throw new Win32Exception();
        }

        try
        {
            var info = new DocInfo { Name = "Label", DataType = "RAW" };
            if (StartDocPrinter(printer, 1, ref info) == 0)
            {
                throw new Win32Exception();
            }

            var data = Encoding.ASCII.GetBytes(zpl);
            if (!WritePrinter(printer, data, data.Length, out _))
            {
                throw new Win32Exception();
            }

            EndDocPrinter(printer);
        }
        finally
        {
            ClosePrinter(printer);
        }
    }
}
