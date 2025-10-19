# kea-scripts

Small collection of helper scripts to interact with Kea DHCP (CSV leases and kea-dhcp4.conf).

Files
- [count_expired.py](count_expired.py) — simple CSV scanner that counts/prints expired leases.
- [kea_show_leases.py](kea_show_leases.py) — pretty-print current kea CSV lease rows.
- [kea_hosts_list.py](kea_hosts_list.py) — extract static hosts/reservations from kea config. 
- [kea_add_host.py](kea_add_host.py) — add a reservation to kea-dhcp4.conf (shows diff before persisting).

Requirements
- Python 3.8+
- Install dependencies:
  ```sh
  pip install -r requirements.txt
  ```

Usage examples

- Show current leases (reads /var/lib/kea/kea-leases4.csv* by default):
  ```sh
  python3 kea_show_leases.py
  ```
  Options: `--leases-glob`, `--conf`, `--sort` (`ip`|`hostname`), `--show-expired`.

- List static hosts from kea config:
  ```sh
  python3 kea_hosts_list.py --config /etc/kea/kea-dhcp4.conf
  ```
  Options: `--sort` (`ip`|`name`|`mac`), `--csv`, `--no-color`.

- Add a host reservation (shows diff and asks for confirmation):
  ```sh
  python3 kea_add_host.py myhost aa:bb:cc:dd:ee:ff 192.168.10.100 --config /etc/kea/kea-dhcp4.conf
  ```

- Count expired leases (simple script reading /var/lib/kea/kea-leases4.csv):
  ```sh
  python3 count_expired.py
  ```

Notes
- Config parsing tolerates comments and trailing commas via `json5` (see [`load_kea_config`](kea_hosts_list.py) and [`load_kea_config`](kea_add_host.py)).
- Lease viewing uses CSVs produced by Kea; timestamps are converted to local time and shown with remaining time by [`format_kea_expire`](kea_show_leases.py).
- DNS reverse lookup uses `socket.gethostbyaddr` in [`resolve_dns`](kea_show_leases.py); resolution failures show `-`.

Contributing
- fixes and improvements are welcome. Keep CLI interface stable where possible.