#!/usr/bin/env python3
import argparse
import csv
import json5
import re
import sys
from ipaddress import ip_address

# Optional color output
try:
    from rich.console import Console
    from rich.table import Table
    HAVE_RICH = True
except ImportError:
    HAVE_RICH = False

def extract_hosts(node, hosts):
    if isinstance(node, dict):
        for key in ("hosts", "reservations"):
            if key in node and isinstance(node[key], list):
                for h in node[key]:
                    # In extract_hosts, erweitern:
                    hosts.append({
                        "name": h.get("hostname", ""),
                        "ip": h.get("ip-address", ""),
                        "mac": h.get("hw-address", ""),
                        "dns": ""
                    })
                    # DNS aus option-data extrahieren
                    options = h.get("option-data", [])
                    for opt in options:
                        if opt.get("name") == "domain-name-servers":
                            hosts[-1]["dns"] = opt.get("data", "")
        for v in node.values():
            extract_hosts(v, hosts)
    elif isinstance(node, list):
        for v in node:
            extract_hosts(v, hosts)

def load_kea_config(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()

    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no valid JSON found.")
    text = text[start:end + 1]

    text = re.sub(r"#.*", "", text)
    text = re.sub(r"//.*", "", text)
    text = re.sub(r",(\s*[}\]])", r"\1", text)

    return json5.loads(text)

def print_table(hosts, use_color):
    if HAVE_RICH and use_color:
        console = Console()
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("NAME", style="bold yellow")
        table.add_column("IP", style="green")
        table.add_column("MAC", style="magenta")
        table.add_column("DNS", style="cyan")

        for h in hosts:
            table.add_row(h["name"], h["ip"], h["mac"], h.get("dns",""))
        console.print(table)
    else:
        width_name = max(len(h["name"]) for h in hosts) if hosts else 4
        width_ip = max(len(h["ip"]) for h in hosts) if hosts else 4
        width_mac = max(len(h["mac"]) for h in hosts) if hosts else 4
        print(f"{'NAME':<{width_name}}  {'IP':<{width_ip}}  {'MAC':<{width_mac}}")
        print("-" * (width_name + width_ip + width_mac + 4))
        for h in hosts:
            print(f"{h['name']:<{width_name}}  {h['ip']:<{width_ip}}  {h['mac']:<{width_mac}}")

def print_csv(hosts):
    writer = csv.writer(sys.stdout)
    writer.writerow(["NAME", "IP", "MAC"])
    for h in hosts:
        writer.writerow([h["name"], h["ip"], h["mac"]])

def main():
    parser = argparse.ArgumentParser(description="List static hosts from kea-dhcp4.conf")
    parser.add_argument("--config", default="/etc/kea/kea-dhcp4.conf", help="Path to kea-dhcp4.conf")
    parser.add_argument("--sort", choices=["ip", "name", "mac"], default="ip",
                        help="Sort output by ip (default), name, or mac")
    parser.add_argument("--csv", action="store_true", help="Output as CSV instead of table")
    parser.add_argument("--no-color", action="store_true", help="Disable color output")
    args = parser.parse_args()

    data = load_kea_config(args.config)

    hosts = []
    extract_hosts(data, hosts)
    hosts = [h for h in hosts if h["ip"] or h["mac"]]

    if args.sort == "ip":
        hosts.sort(key=lambda h: ip_address(h["ip"]) if h["ip"] else ip_address("0.0.0.0"))
    elif args.sort == "name":
        hosts.sort(key=lambda h: h["name"].lower())
    else:
        hosts.sort(key=lambda h: h["mac"])

    use_color = not args.no_color and sys.stdout.isatty()

    if args.csv:
        print_csv(hosts)
    else:
        print_table(hosts, use_color)

if __name__ == "__main__":
    main()
