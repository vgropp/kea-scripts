#!/usr/bin/env python3
import csv, time

now = int(time.time())
count_expired = 0
with open("/var/lib/kea/kea-leases4.csv", encoding="utf-8", errors="replace") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if int(row["expire"]) < now:
            print(f"Abgelaufen: {row['hwaddr']} - {row['address']} (abgelaufen am {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(int(row['expire'])) )})")
            count_expired += 1

print(f"Abgelaufene Leases: {count_expired}")
