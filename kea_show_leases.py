#!/usr/bin/env python3
import csv
import socket
import argparse
import json5
import time
import glob
from datetime import datetime, timezone

from collections import defaultdict
from rich.console import Console
from rich.table import Table
from rich import box

LEASES_GLOB = "/var/lib/kea/kea-leases4.csv*"
KEA_CONF = "/etc/kea/kea-dhcp4.conf"

def load_leases(glob_path):
    leases = defaultdict(list)
    for csv_file in sorted(glob.glob(glob_path)):
        with open(csv_file, encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                leases[row["hwaddr"]].append(row)
    return leases

def get_latest_leases(leases, show_expired=False):
    now = int(time.time())
    latest = {}
    for hw, entries in leases.items():
        entries_sorted = sorted(entries, key=lambda x: int(x["expire"]), reverse=True)
        for entry in entries_sorted:
            if not show_expired and int(entry["expire"]) < now:
                continue
            latest[hw] = entry
            break
    return latest

def load_reservations(conf_path):
    with open(conf_path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    text = json5.loads(text)
    reservations = set()
    dhcp4 = text.get("Dhcp4", {})
    for res in dhcp4.get("reservations", []):
        reservations.add(res.get("ip-address"))
    return reservations

def resolve_dns(ip):
    try:
        return socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror, socket.timeout):
        return "-"

def format_kea_expire(expire_str: str) -> str:
    expire_ts = int(expire_str)
    expire_utc = datetime.fromtimestamp(expire_ts, tz=timezone.utc)
    expire_local = expire_utc.astimezone()  

    now = datetime.now().astimezone()
    diff = expire_local - now
    total_minutes = int(diff.total_seconds() / 60)

    if total_minutes < 60:
        remaining = f"in {total_minutes} Min"
    else:
        hours = total_minutes // 60
        minutes = total_minutes % 60
        remaining = f"in {hours} h {minutes} min"

    return f"{expire_local.strftime('%d.%m.%Y %H:%M:%S')} ({remaining})"

def display_leases_table(latest_leases, reservations, sort_by="ip"):
    console = Console()
    table = Table(title="current DHCP Leases", box=box.SIMPLE_HEAVY)
    table.add_column("Hostname", style="cyan", no_wrap=True)
    table.add_column("IP", style="green")
    table.add_column("MAC", style="magenta")
    table.add_column("DNS (reverse)", style="yellow")
    table.add_column("Quelle", style="bold")
    table.add_column("Expire", style="bold")
    table.add_column("Valid", style="bold")

    now = int(time.time())

    def sort_key(entry):
        if sort_by == "ip":
            parts = entry["address"].split(".")
            return tuple(int(p) for p in parts)
        else:
            return entry.get("hostname","")

    sorted_entries = sorted(latest_leases.values(), key=sort_key)

    for entry in sorted_entries:
        ip = entry["address"]
        expire = int(entry["expire"])
        if ip in reservations:
            source = "[green]reservation[/green]"
        else:
            source = "[yellow]dynamic[/yellow]"

        row_style = "red" if expire < now else None

        table.add_row(
            entry.get("hostname","-"),
            ip,
            entry["hwaddr"],
            resolve_dns(ip),
            source,
            format_kea_expire(entry["expire"]),
            entry.get("valid_lifetime","-"),
            style=row_style
        )

    console.print(table)

def main():
    parser = argparse.ArgumentParser(description="show current DHCP Leases from kea-leases CSVs")
    parser.add_argument("--leases-glob", default=LEASES_GLOB, help="path/glob for kea-leases CSVs")
    parser.add_argument("--conf", default=KEA_CONF, help="path of kea-dhcp4.conf")
    parser.add_argument("--sort", choices=["ip","hostname"], default="ip")
    parser.add_argument("--show-expired", action="store_true")
    args = parser.parse_args()

    leases = load_leases(args.leases_glob)
    latest_leases = get_latest_leases(leases, show_expired=args.show_expired)
    reservations = load_reservations(args.conf)
    display_leases_table(latest_leases, reservations, sort_by=args.sort)

if __name__ == "__main__":
    main()
