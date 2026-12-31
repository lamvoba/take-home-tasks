# Windows dependencies: usual verdict, replacement and trap

The verdict here is the usual one. The code in front of you decides: a registry read is configuration
in one application and the product in another, such as a registry editor.

1. [Usually accidental](#usually-accidental)
2. [Usually real](#usually-real)
3. [Silent](#silent)
4. [Not a problem, although it looks like one](#not-a-problem-although-it-looks-like-one)
5. [By stack](#by-stack)

## Usually accidental

| Found | What it is for | On Linux | Trap |
| --- | --- | --- | --- |
| Registry | Configuration | Environment variables or the standard configuration system | Existing installations must copy their value before the update |
| Event Log, performance counters | Logging, metrics | Standard output; OpenTelemetry later | Someone may have alerts on the old event source |
| `C:\ProgramData\…`, `%APPDATA%`, UNC paths | Where files live | A configurable folder, mounted as a volume if the data must survive | On Linux `C:\x\y` is a valid file *name*, so a write succeeds in the wrong place |
| DPAPI (`ProtectedData`), Windows Credential Manager | Keeping a secret | The platform's secret store, passed in as an environment variable or a mounted file | The old file can only be decrypted on the old machine. Plan that step. |
| Windows service or IIS hosting | Keeping the process running | The container runtime | IIS may also provide HTTPS, login, URL rewriting and request limits. List what gets lost. |
| `Integrated Security=true`, Windows login | Authentication | SQL login or managed identity; Kerberos with a keytab if it has to stay | Works in development, fails in the container. Test against a real server or say it wasn't tested. |
| `localhost` in a listen address or a connection string | Everything ran on one machine | Listen on all interfaces; make the other address a setting | Inside a container, `localhost` is the container itself. Opening the address also removes a protection if the API has no login. |
| WMI for machine facts | CPU, disk, uptime | Runtime APIs or `/proc` | Inside a container the numbers describe the container or the host, not "the server" |
| Task Scheduler, `.bat`, PowerShell | Jobs around the application | A scheduler of the platform, or shell scripts | Often not in the repository. Ask. |
| MSMQ | Queue | A cross-platform broker | It changes delivery guarantees, so it is a design decision |
| Named pipe, global mutex | Local communication, single instance | HTTP or a Unix socket; one replica or a distributed lock | A mutex doesn't protect across containers |

## Usually real

| Found | Why | Options |
| --- | --- | --- |
| Installed printers, spooler (`winspool`, `PrinterSettings`) | The answer is that machine's printers | Keep on a Windows host. A network printer that accepts raw data or IPP can be reached from Linux directly, but that is new code to test on the device. |
| GDI+ (`System.Drawing`) | Not supported outside Windows since .NET 7 | Keep on Windows, or replace it with a cross-platform library and compare the output. Such a library needs fonts in the image: without them text can be blank without an error. |
| COM, Office automation, vendor DLLs | Binary Windows components | Keep on Windows, or replace with a library for the file format. Ask the vendor for a Linux build. |
| P/Invoke into `kernel32`, `user32`, … | Depends on the call | Read what it is used for. Many calls now have a counterpart in the runtime. |
| WinForms, WPF | Desktop UI | Not a container workload. Look for a service inside it that can be separated. |
| Active Directory management | Changes the Windows domain | Plain LDAP queries often work from Linux; administration usually stays |

## Silent

Nothing fails at build time, and often nothing fails at startup.

| Found | What differs on Linux | What to do |
| --- | --- | --- |
| File name case | `Logo.png` and `logo.png` are two files | Use the exact name; the scanner lists mismatches under `case` |
| `\` in paths | It is an ordinary character, so the file isn't found or gets a strange name | `Path.Combine` or `os.path.join` with separate parts |
| Culture formatting | Images without ICU data throw or fall back to an invariant format | Choose a base image with ICU. `linux-container-implement` lists which ones have it. |
| Time zones | Images without zone data can't find any zone. Local time is normally UTC in a container. | Choose a base with zone data, and never rely on the server's local time |
| Default text encoding | Windows may use a code page such as 1252, Linux uses UTF-8 | Name the encoding when reading and writing |
| Line ends | `\n` instead of `\r\n` | Matters for files and protocols that other systems read |
| Sorting and comparing text | Depends on the culture data | Compare ordinally where a machine reads the result |
| File locks | Mostly advisory, so two processes can write at the same time | Look for code that uses a locked file as a mutex |
| Special folders | .NET maps `CommonApplicationData` to `/usr/share`; `ApplicationData` is empty if the home folder doesn't exist | Make the folder a setting |
| Fonts | None in most images | Install the ones that the output needs |
| Shutdown | The runtime sends `SIGTERM`, then kills the process after a grace period | Check that running work finishes |

## Not a problem, although it looks like one

- `UseWindowsService()` in .NET does nothing unless the process runs as a Windows service. It can stay.
- A `net8.0-windows` target proves nothing by itself. Look for the API call behind it.
- A solution with `net*-windows` projects can build on Linux. That doesn't show that it runs there.
- `Microsoft.Win32.*` files in the .NET runtime folder of an image belong to the runtime. Only look at
  the application's own folder.

## By stack

**.NET 5 and later.** A `net8.0` project can't reference a `net8.0-windows` project (error `NU1201`), so
splitting projects lets the compiler guard the boundary. Building a Windows target on Linux may need
`EnableWindowsTargeting`.

**.NET Framework (`net4x`).** It doesn't run in a Linux container; it has to be ported to modern .NET
first. `System.Web`, WebForms, WCF services, Remoting and multiple AppDomains decide the effort. Estimate
that before promising a container, and offer a Windows container as an interim step if it helps.

**Python.** `winreg`, `win32*`, `wmi`, `msvcrt`, `os.startfile`, `ctypes.windll`. `open()` without
`encoding` uses the system's encoding, so files written on Windows may be in a code page. Locale names
such as `German_Germany.1252` don't exist on Linux.

**Node.js.** `node-windows`, `edge-js`, `winreg`, `process.env.APPDATA`, and starting `.cmd` files. Native
modules must be installed inside the image, not copied from a Windows `node_modules`. `require` with the
wrong case only fails on Linux.

**Java and Kotlin.** JNI or JNA libraries that load a `.dll`, `\` in paths, the default character set
before Java 18, and missing fonts in headless images.

**C, C++, Go, Rust.** `windows.h`, build tags such as `_windows.go`, MSVC project files. Find out whether
a Linux build ever existed.
