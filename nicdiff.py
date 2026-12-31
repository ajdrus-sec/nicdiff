"""Compare two local IPv4 snapshots taken on the same Windows computer."""

import argparse
from ipaddress import IPv4Address, IPv4Interface
import json
from pathlib import Path
import sys


def load(path):
    # Windows PowerShell 5.1 writes a BOM when Out-File uses UTF-8.
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    host = raw["host"]
    if not isinstance(host, str) or not host.strip() or not isinstance(raw["interfaces"], list):
        raise ValueError(f"{path}: expected a host and an array of interfaces")
    rows = {}
    for entry in raw["interfaces"]:
        key, name = entry["id"], entry["name"]
        if not all(isinstance(s, str) and s.strip() for s in (name, key)):
            raise ValueError(f"{path}: invalid interface name or id")
        key = key.casefold()
        if key in rows:
            raise ValueError(f"{path}: duplicate interface id {key}")
        row = {"name": name}
        for field in ("addresses", "gateways", "dns"):
            items = entry[field]
            if not isinstance(items, list) or not all(isinstance(a, str) for a in items):
                raise ValueError(f"{path}: {name}.{field} must be a list of strings")
            if field == "addresses":
                if any("/" not in ip for ip in items):
                    raise ValueError(f"{name}: missing prefix length")
                values = [str(IPv4Interface(ip)) for ip in items]
            else:
                values = [str(IPv4Address(ip)) for ip in items]
            # Adapter enumeration can move around. DNS server order is worth keeping.
            row[field] = values if field == "dns" else sorted(set(values))
        rows[key] = row
    return host, rows


def show(values):
    return ", ".join(values) or "(none)"


def compare(before, after):
    host, old = before
    other, new = after
    if host.casefold() != other.casefold():
        raise ValueError(f"different computers: {host} and {other}")

    for key in sorted(old.keys() | new.keys()):
        if key not in old:
            yield f"{new[key]['name']}: now present"
            continue
        if key not in new:
            yield f"{old[key]['name']}: no longer in the capture"
            continue

        left, right = old[key], new[key]
        name = right["name"]
        if name != left["name"]:
            yield f"{left['name']}: renamed to {name}"
        for field in ("addresses", "gateways", "dns"):
            a, b = left[field], right[field]
            if a == b:
                continue
            label = "dns order" if field == "dns" and sorted(a) == sorted(b) else field
            yield f"{name} / {label}: {show(a)} -> {show(b)}"

        if left["gateways"] and not right["gateways"]:
            yield f"{name}: check why this adapter lost its IPv4 default route"
        if left["dns"] and not right["dns"]:
            yield f"{name}: no IPv4 DNS servers listed after the change"
        ips = [IPv4Interface(ip).ip for ip in right["addresses"]]
        if ips and all(ip.is_link_local for ip in ips) and right["addresses"] != left["addresses"]:
            yield f"{name}: only link-local IPv4 addresses; check the lease if DHCP is expected"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        changes = list(compare(load(args.before), load(args.after)))
    except (OSError, ValueError, KeyError, TypeError) as err:
        print(f"nicdiff: {err}", file=sys.stderr)
        return 2
    print("\n".join(changes) or "No changes in the captured fields.")
    return 1 if changes else 0


if __name__ == "__main__":
    sys.exit(main())
