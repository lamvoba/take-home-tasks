import os
import tempfile
import unittest

import scan_coupling


class ScanTests(unittest.TestCase):
    def scan(self, files):
        with tempfile.TemporaryDirectory() as root:
            for name, text in files.items():
                path = os.path.join(root, name)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            return {(h["group"], h["file"].replace(os.sep, "/"), h["line"]) for h in scan_coupling.scan(root)["hits"]}

    def test_finds_windows_calls_across_stacks(self):
        found = self.scan({
            "a/Config.cs": 'var x = 1;\nusing var k = Registry.LocalMachine.OpenSubKey("a");',
            "b/main.py": "import winreg\n",
            "c/index.js": "const dir = process.env.APPDATA;\n",
            "d/app.config": '<add connectionString="Server=x;Integrated Security=true" />',
        })
        self.assertLessEqual(
            {("api", "a/Config.cs", 2), ("api", "b/main.py", 1), ("host", "c/index.js", 1), ("api", "d/app.config", 1)}, found)

    def test_reports_files_without_a_windows_call_in_a_windows_project(self):
        project = "<Project><PropertyGroup><TargetFramework>net8.0-windows</TargetFramework></PropertyGroup></Project>"
        found = self.scan({
            "win/win.csproj": project,
            "win/Stats.cs": "class Stats { int Value = 42; }",
            "win/Draw.cs": "using System.Drawing;",
        })
        self.assertIn(("misplaced", "win/Stats.cs", 1), found)
        self.assertNotIn(("misplaced", "win/Draw.cs", 1), found)

    def test_reports_a_file_name_that_differs_only_in_case(self):
        files = {"Data/prices.csv": "a", "Load.cs": 'Open("Data/Prices.csv");\nOpen("Data/prices.csv");'}
        found = self.scan(files)
        self.assertIn(("case", "Load.cs", 1), found)
        self.assertNotIn(("case", "Load.cs", 2), found)

    def test_reports_backslash_paths_in_both_string_forms(self):
        found = self.scan({"Load.cs": 'var a = @"\\Data\\x";\nvar b = "Data\\\\x";\nvar c = "Data/x";'})
        self.assertLessEqual({("silent", "Load.cs", 1), ("silent", "Load.cs", 2)}, found)
        self.assertNotIn(("silent", "Load.cs", 3), found)

    def test_reports_addresses_that_only_work_on_the_same_machine(self):
        found = self.scan({
            "Program.cs": 'builder.WebHost.UseUrls("http://localhost:5080");\nbuilder.WebHost.UseUrls("http://+:5080");',
            "appsettings.json": '{ "Db": "Server=localhost;Database=x" }',
        })
        self.assertLessEqual({("host", "Program.cs", 1), ("host", "appsettings.json", 1)}, found)
        self.assertNotIn(("host", "Program.cs", 2), found)

    def test_stays_quiet_on_portable_code(self):
        self.assertEqual(set(), self.scan({
            "main.py": "import os\nprint(os.path.join('data', 'x'))\n",
            "App.cs": 'using System.Drawing.Primitives;\n[DllImport("libc")] static extern int getpid();\nvar u = "http://example.org:8080";',
        }))


if __name__ == "__main__":
    unittest.main()
