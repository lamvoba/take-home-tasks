using System.Security.Cryptography;
using System.Text;

namespace FreightDesk.Service;

public static class TokenStore
{
    public static string Read(string path) =>
        Encoding.UTF8.GetString(ProtectedData.Unprotect(File.ReadAllBytes(path), null, DataProtectionScope.LocalMachine));
}
