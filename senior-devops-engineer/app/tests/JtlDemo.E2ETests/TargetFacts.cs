using Xunit;

namespace JtlDemo.E2ETests;

public sealed class WindowsTargetFactAttribute : FactAttribute
{
    public WindowsTargetFactAttribute()
    {
        if (!ServiceTarget.IsWindows)
        {
            Skip = "Windows-only capability; the target is Linux.";
        }
    }
}

public sealed class LinuxTargetTheoryAttribute : TheoryAttribute
{
    public LinuxTargetTheoryAttribute()
    {
        if (ServiceTarget.IsWindows)
        {
            Skip = "Checks the Linux exclusion list; the target is Windows.";
        }
    }
}
