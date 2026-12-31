#!/usr/bin/env python3
"""List the places where a codebase may depend on Windows, as candidates to read and judge.

Usage: scan_coupling.py [ROOT] [--json]

Groups:
  api      calls a Windows API or a package that wraps one
  build    the project or its packages target Windows
  host     paths, scripts and hosting that assume a Windows machine
  silent   compiles and starts on Linux but may answer differently
  misplaced  a file in a Windows-only project in which no Windows API was found
  case     a file name in the code that matches a real file only when case is ignored

A hit is not a verdict, and no hits is not proof: the scan is text matching.
"""
import argparse
import json
import os
import re
import sys

SKIP_DIRS = {
    ".git", ".hg", ".svn", ".vs", ".idea", ".vscode", ".claude", "bin", "obj", "node_modules", "packages",
    "dist", "build", "out", "target", "venv", ".venv", "env", "__pycache__", "vendor", ".tox", ".mypy_cache",
    "ai-journey",
}
DOTNET = {".cs", ".vb", ".fs"}
PROJECTS = {".csproj", ".vbproj", ".fsproj"}
MSBUILD = PROJECTS | {".props", ".targets"}
PYTHON = {".py", ".pyw"}
NODE = {".js", ".cjs", ".mjs", ".ts", ".tsx", ".jsx"}
JVM = {".java", ".kt", ".kts", ".scala", ".groovy", ".gradle"}
NATIVE = {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".rs", ".go"}
SCRIPTS = {".ps1", ".psm1", ".bat", ".cmd", ".vbs"}
CONFIG = {".json", ".xml", ".config", ".yml", ".yaml", ".ini", ".toml", ".env", ".properties", ".txt", ".cfg"}
SOURCE = DOTNET | PYTHON | NODE | JVM | NATIVE
TEXT = SOURCE | MSBUILD | SCRIPTS | CONFIG | {".sln", ".sql", ".cshtml", ".razor", ".aspx", ".asmx", ".svc"}
MAX_BYTES = 2_000_000

RULES = [
    ("api", "registry", SOURCE, r"Microsoft\.Win32|\bRegistry(?:Key)?\.(?:LocalMachine|CurrentUser|GetValue|SetValue|OpenBaseKey)|\bwinreg\b|\bRegOpenKeyEx|WinRegistry|\bregedit\b"),
    ("api", "event log or counters", SOURCE, r"\bEventLog\b|\bPerformanceCounter\b|win32evtlog|ReportEvent[AW]?\b"),
    ("api", "GDI+ drawing", DOTNET, r"\bSystem\.Drawing\b(?!\.Primitives)"),
    ("api", "printing", SOURCE, r"System\.Drawing\.Printing|System\.Printing|\bPrinterSettings\b|winspool|\bwin32print\b"),
    ("api", "desktop UI", DOTNET, r"System\.Windows\.(?:Forms|Controls|Media|Threading)|Microsoft\.UI\.Xaml"),
    ("api", "WMI", SOURCE, r"System\.Management\b|ManagementObjectSearcher|\bWin32_[A-Z]\w+|\bimport wmi\b"),
    ("api", "COM or Office", SOURCE, r"\[ComImport|GetTypeFromProgID|CreateObject\(|Marshal\.GetActiveObject|Office\.Interop|win32com|\bActiveXObject\b|CoCreateInstance"),
    ("api", "native Windows library", SOURCE, r"(?i)(?:DllImport|LibraryImport)\w*\(\s*@?\"(?!lib)[^\"]+\"|\b(?:kernel32|user32|advapi32|gdi32|ntdll|shell32|crypt32|secur32|netapi32|ole32|winmm)\b|ctypes\.(?:windll|WinDLL|oledll)|#\s*include\s*<windows\.h>|golang\.org/x/sys/windows"),
    ("api", "Windows identity or DPAPI", SOURCE, r"WindowsIdentity|WindowsPrincipal|WindowsImpersonat|\bProtectedData\b|\bDpapi|DataProtectionScope|\bNegotiateDefaults|System\.DirectoryServices|FileSecurity\b|win32security|win32crypt"),
    ("api", "Windows service control", SOURCE, r"\bServiceBase\b|\bServiceController\b|win32service|\bnode-windows\b"),
    ("api", "message queue or distributed transactions", SOURCE, r"System\.Messaging|\bMessageQueue\b|\bMSMQ\b|TransactionManager\.ImplicitDistributedTransactions"),
    ("api", "Windows-only database driver", SOURCE | CONFIG, r"(?i)Microsoft\.(?:Jet|ACE)\.OLEDB|System\.Data\.OleDb|\(localdb\)|AttachDbFilename"),
    ("api", "integrated database login", SOURCE | CONFIG, r"(?i)(?:Integrated Security|Trusted_Connection)\s*=\s*(?:true|yes|sspi)"),
    ("api", "pywin32 or similar", PYTHON, r"^\s*(?:import|from)\s+(?:win32\w+|pywintypes|pythoncom|winsound|msvcrt)\b"),
    ("build", "Windows target framework", MSBUILD, r"<TargetFrameworks?>[^<]*-windows[^<]*<|<UseWPF>\s*true|<UseWindowsForms>\s*true|<RuntimeIdentifiers?>[^<]*win-|<EnableWindowsTargeting>"),
    ("build", ".NET Framework", MSBUILD, r"<TargetFrameworks?>[^<]*\bnet4\d|<TargetFrameworkVersion>v[1-4]"),
    ("build", "Windows package", MSBUILD | {".config"}, r"(?i)(?:Include|id)=\"(?:Microsoft\.Win32\.\w+|System\.Drawing\.Common|System\.Diagnostics\.(?:EventLog|PerformanceCounter)|System\.Management|System\.DirectoryServices[\w.]*|System\.ServiceProcess\.ServiceController|System\.Security\.Cryptography\.ProtectedData|System\.Data\.OleDb|Microsoft\.Windows\.\w+|Microsoft\.AspNetCore\.Server\.(?:HttpSys|IIS\w*)|Microsoft\.Extensions\.Hosting\.WindowsServices|[\w.]*\.(?:win-x64|win-x86|WinForms|Wpf))\""),
    ("build", "Windows package", {".txt", ".toml", ".cfg", ".json"}, r"(?i)\bpywin32\b|\bpypiwin32\b|\bwmi\b\s*[=<>~]|\"(?:node-windows|winreg|regedit|node-printer|edge-js|windows-\w+)\"\s*:"),
    ("build", "Windows file reference", MSBUILD, r"(?i)<HintPath>|<COMReference|Command=\"[^\"]*(?:\.bat|\.cmd|\.exe|xcopy|powershell)"),
    ("host", "drive or UNC path", SOURCE | CONFIG, r"(?<![A-Za-z])[A-Za-z]:(?:\\\\|\\|/)(?=[\w%{$ ])|\"\\\\\\\\\\\\\\\\[\w.$-]+|@\"\\\\\\\\[\w.$-]+"),
    ("host", "Windows folder variable", SOURCE | CONFIG, r"(?i)%(?:APPDATA|PROGRAMDATA|LOCALAPPDATA|TEMP|USERPROFILE|WINDIR|PROGRAMFILES)%|SpecialFolder\.\w+|environ(?:\.get)?[\[(]\s*['\"](?:APPDATA|PROGRAMDATA|LOCALAPPDATA|USERPROFILE)|process\.env\.(?:APPDATA|PROGRAMDATA|LOCALAPPDATA|USERPROFILE)"),
    ("host", "Windows process", SOURCE, r"(?i)[\"'](?:cmd|powershell|wscript|cscript|net|sc|reg|wmic|rundll32|msiexec|tasklist)(?:\.exe)?[\"' ]|[\"'][^\"'\n]*\w\.(?:exe|bat|cmd|ps1)\b"),
    ("host", "Windows hosting", SOURCE | CONFIG, r"UseWindowsService|AddWindowsService|UseIIS\w*|UseHttpSys|\bAspNetCoreModule\w*|<system\.webServer>|HttpContext\.Current\b"),
    ("host", "localhost address", SOURCE | CONFIG, r"(?i)(?:UseUrls|\bListen\w*|\bbind\w*|\burls?\b|\bhost\b|\bserver\b|\bdata source\b)[^\n]{0,40}?(?:localhost|127\.0\.0\.1|\(local\))"),
    ("host", "Windows script", SCRIPTS, None),
    ("host", "named pipe or global mutex", SOURCE, r"NamedPipe(?:Server|Client)Stream|Global\\\\|\\\\\\\\\.\\\\pipe"),
    ("silent", "backslash path", SOURCE | CONFIG, r"[\"'][\w. -]+(?:\\\\[\w. {}$-]+)+[\"']|@\"\\?[\w. -]+(?:\\[\w. {}$-]+)+\"|[\"']\\\\[\"']|'\\\\'"),
    ("silent", "culture or formatting", DOTNET, r"new CultureInfo\(|GetCultureInfo\(|CurrentCulture|CreateSpecificCulture|\.ToString\(\"[CNDFGPcnfgp]\d*\"|:[CNPcnp]\d*\}"),
    ("silent", "time zone", SOURCE, r"FindSystemTimeZoneById|TimeZoneInfo\.Local|DateTime\.Now\b|\b\w+(?: \w+)* Standard Time\b|\bpytz\b|\bZoneInfo\("),
    ("silent", "code page", SOURCE, r"Encoding\.(?:Default|GetEncoding)|(?i:windows-?125\d|\bcp125\d|\bcp437\b|\bmbcs\b)"),
    ("silent", "CRLF", SOURCE, r"\\r\\n"),
    ("silent", "platform check", SOURCE, r"OperatingSystem\.IsWindows|RuntimeInformation\.IsOSPlatform|SupportedOSPlatform|sys\.platform|platform\.system\(|process\.platform|os\.name\b|_WIN32|runtime\.GOOS|#if\s+\w*WINDOWS"),
]
COMPILED = [(group, name, exts, re.compile(rx, re.M) if rx else None) for group, name, exts, rx in RULES]
LITERAL = re.compile(r"[\"']([^\"'\n]{1,200}\.[A-Za-z][A-Za-z0-9]{0,5})[\"']")
WINDOWS_PROJECT = re.compile(r"<TargetFrameworks?>[^<]*-windows")


def walk(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            yield os.path.join(folder, name)


def read(path):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return None
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    return raw.decode("utf-8", "replace")


def scan(root):
    paths = list(walk(root))
    real_names = {}
    for p in paths:
        real_names.setdefault(os.path.basename(p).lower(), set()).add(os.path.basename(p))

    hits, scanned, unread, windows_projects = [], [], [], []
    for path in paths:
        ext = os.path.splitext(path)[1].lower()
        if ext not in TEXT:
            continue
        rel = os.path.relpath(path, root)
        text = read(path)
        if text is None:
            unread.append(rel)
            continue
        scanned.append(rel)
        lines = text.splitlines()
        if ext in PROJECTS and WINDOWS_PROJECT.search(text):
            windows_projects.append(os.path.dirname(path))
        for group, name, exts, rx in COMPILED:
            if ext not in exts:
                continue
            if rx is None:
                hits.append({"group": group, "kind": name, "file": rel, "line": 1, "text": "(whole file)"})
                continue
            for number, line in enumerate(lines, 1):
                if not rx.search(line):
                    continue
                same = next((h for h in hits if (h["group"], h["file"], h["line"]) == (group, rel, number)), None)
                if same:
                    same["kind"] += f", {name}"
                else:
                    hits.append({"group": group, "kind": name, "file": rel, "line": number, "text": line.strip()[:160]})
        if ext in SOURCE | CONFIG:
            for number, line in enumerate(lines, 1):
                for literal in LITERAL.findall(line):
                    base = re.split(r"[\\/]+", literal)[-1]
                    actual = real_names.get(base.lower())
                    if actual and base not in actual:
                        hits.append({"group": "case", "kind": f"file is named {sorted(actual)[0]}", "file": rel, "line": number, "text": line.strip()[:160]})

    api_files = {h["file"] for h in hits if h["group"] in ("api", "host")}
    for project in windows_projects:
        prefix = os.path.relpath(project, root)
        prefix = "" if prefix == "." else prefix + os.sep
        for rel in scanned:
            if rel.startswith(prefix) and os.path.splitext(rel)[1].lower() in DOTNET and rel not in api_files:
                hits.append({"group": "misplaced", "kind": "no Windows API found", "file": rel, "line": 1, "text": "sits in a Windows-only project"})
    return {"root": os.path.abspath(root), "files_scanned": len(scanned), "files_unread": unread, "hits": hits}


def report(result):
    out = [f"Scanned {result['files_scanned']} files in {result['root']}."]
    if result["files_unread"]:
        out.append(f"Not read (too large or unreadable): {', '.join(result['files_unread'])}")
    for group in ("api", "build", "host", "silent", "misplaced", "case"):
        found = [h for h in result["hits"] if h["group"] == group]
        out.append(f"\n## {group}: {len(found)}")
        for h in found:
            out.append(f"- {h['file']}:{h['line']}  [{h['kind']}]  {h['text']}")
    out.append("\nThese are candidates. Read each file before judging it, and read the entry points and project references too.")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not os.path.isdir(args.root):
        sys.exit(f"Not a folder: {args.root}")
    result = scan(args.root)
    print(json.dumps(result, indent=2) if args.json else report(result))


if __name__ == "__main__":
    main()
