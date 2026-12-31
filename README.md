# nicdiff

A PC moves to another desk. It can still reach a printer by IP, but the internal print server name no longer resolves. What changed on the PC?

### Try the ticket

Download the repo and open a terminal in its directory. Python 3.10+ is enough for the two synthetic captures.

```console
$ python nicdiff.py before.json after.json
Ethernet / dns: 192.0.2.10, 192.0.2.11 -> 198.51.100.53
```

The IP address, prefix and gateway stayed the same in these files. The list of DNS servers changed. That is a lead, not a DNS test.

**Ärende till nätverksgruppen:** Efter platsbytet fungerar utskrift via IP men inte via namn. Datorn har fått en annan DNS-server. Kontrollera vilken DNS-server som ska delas ut på det nya uttaget och jämför ett uppslag av samma fullständiga namn från en fungerande dator. Vänta med att ändra klientens inställningar.

One way to check that lead in your own Windows lab is to run `Resolve-DnsName` for the same internal name on both machines. Compare the response or error. If both succeed, check the short name and DNS suffix before blaming the server.

### Capture locally on Windows

From a PowerShell prompt in the project directory, on the **same PC**, at two different points in time:

```powershell
.\capture.ps1 -Path "$env:TEMP\desk-working.json"
# Reproduce the issue, then capture the second state.
.\capture.ps1 -Path "$env:TEMP\desk-fault.json"
python .\nicdiff.py "$env:TEMP\desk-working.json" "$env:TEMP\desk-fault.json"
```

The script reads local adapter settings. It writes one new file and won't overwrite an existing one. Keep captures private: they contain the computer name, adapter IDs and internal addresses. The bundled examples use documentation addresses.

### Reading a diff

- Interfaces are paired by GUID. A renamed adapter is still the same adapter. An unplugged dock can disappear from the capture.
- Address and gateway order is ignored. DNS order is retained. A different order does not tell you which resolver answered.
- Only up adapters, preferred IPv4 addresses, IPv4 default next hops and IPv4 DNS servers are included. No IPv6, suffix search list, route metrics, VLAN IDs or connectivity tests.
- A link-local address is a reason to check a lease **if** the adapter is meant to use DHCP. A missing gateway on one adapter does not prove that the computer is offline.

Exit codes: `0` same fields, `1` differences, `2` invalid input or different computers. Run `python -m unittest -v` for the offline tests. The synthetic tests cover the Python comparison, not live Windows collection.
