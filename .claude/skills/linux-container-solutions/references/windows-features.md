# Windows features: replacements and ways to keep them

1. [Replacements for approach C](#replacements-for-approach-c)
2. [Printing with CUPS](#printing-with-cups)
3. [Reaching Windows for approach B](#reaching-windows-for-approach-b)
4. [Routing for approach A](#routing-for-approach-a)

Check current versions, licenses and support dates before recommending a product.

## Replacements for approach C

| Windows feature | Possible replacement | What changes, and what to test |
| --- | --- | --- |
| Print spooler, installed printers | CUPS; or send straight to a network printer (IPP, or raw data on port 9100) | See [below](#printing-with-cups). The printers must be reachable by network. |
| GDI+ drawing (`System.Drawing`) | SkiaSharp, ImageSharp | Bytes, fonts and text width differ. Install fonts in the image: without them text can be blank without an error. |
| PDF and report engines | The vendor's Linux edition, or a PDF library | Templates may need converting. Compare real documents, not a sample. |
| Office automation | A library for the file format, or LibreOffice without a screen | Formulas, macros and layout |
| COM or vendor DLL | A Linux build from the vendor, or their web API | Without one of these, C isn't possible for this feature |
| MSMQ | RabbitMQ or a cloud queue | Order, transactions, what happens to waiting messages |
| Active Directory queries | LDAP | Changes to the domain usually need Windows tools |
| Windows login | OpenID Connect, or Kerberos with a keytab | Every client is affected |
| DPAPI-protected data | A secret store or a key file | Old data can only be decrypted on the old machine. Export it before that machine goes away. |
| File share | The same share, mounted into the container | Permissions, case of names, locks |
| Task Scheduler | A scheduler of the platform | Time zone, overlapping runs |
| MDB or ACE database files | A database server | Migration of the data |

## Printing with CUPS

Tested on 2026-12-31 with CUPS 2.4.21 in containers and a stand-in for the printer that listened on port
9100. Not tested with a real printer.

**Works.** The application's container only needs the package `cups-client` and the variable
`CUPS_SERVER=host:631`. It ran as a non-root user with a read-only file system. `lp -d NAME -o raw` delivered
label data unchanged.

**Traps**

| Situation | What happened | What to do |
| --- | --- | --- |
| CUPS server is down | `lpstat -e` prints nothing and **exits with 0**, just like "no printers" | Use `lpstat -a`, which exits with 1, and return an error to the client |
| Printer is off | `lp` exits with 0, and the job waits in the queue | "Accepted" is not "printed". Say so in the API, and look at the queue in the monitoring. |
| Raw queue, as for label printers | CUPS warns that raw queues are deprecated and will stop working in a future version | Pin the version, or send to port 9100 directly |
| Printer name doesn't exist | `lp` exits with 1 | Return an error |

**What changes for users**

- The list shows the queues of the CUPS server, not the printers installed on the old Windows machine.
  Somebody has to create those queues, and names may differ.
- Windows drivers aren't used. Printers without IPP or a CUPS driver may not work, or lose features such as
  trays and finishing.
- A printer that is attached by cable to the old server has to move to the network or to another machine.

Run the CUPS server separately, not inside the application's container: it needs more rights, keeps state,
and has its own life cycle. Once it accepts clients from the network, limit who can reach it.

For one or two network label printers, a direct connection to port 9100 is less to run than CUPS, but there
is no queue: if the printer is off, the request fails.

## Reaching Windows for approach B

| Way | Use it for | Limits |
| --- | --- | --- |
| **Small HTTP service that hosts the existing Windows code** | Almost everything; the code and its output stay the same | You write and run a second service |
| IPP to the Windows print server | Sending a job to a known printer | "List all printers" isn't part of the standard protocol. Needs the Windows role for it. |
| SMB printer through CUPS | Sending jobs without new code on Windows | Windows credentials inside the Linux side |
| LPR/LPD | Nothing new | Deprecated by Microsoft |

Decide these points in the comparison, because they cause most of the effort:

- **Protection:** the service has real effects, so limit it by firewall **and** add a login between the two.
- **Time:** set a limit, and tell the client whether Windows was unreachable (502) or slow (504).
- **Repeats:** a timeout doesn't mean that nothing was printed. Jobs need an ID, and no automatic retry.
- **Account:** the list of printers depends on the user the service runs as.
- **Support:** Microsoft doesn't support `System.Drawing.Printing` in a Windows service or ASP.NET.

## Routing for approach A

Use the reverse proxy, ingress or gateway that already exists, and don't write one. List what Linux serves
and send **everything else** to Windows, so that a forgotten route still works. ASP.NET Core ignores upper
and lower case in paths; most proxies don't.

If the Windows application keeps **all** its endpoints, "send everything to Windows" is a complete rollback.
