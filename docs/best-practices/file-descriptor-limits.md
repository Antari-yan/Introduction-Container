# File descriptor limits
Many Linux distributions limit the open files per process to `1024`.  
Services handling many sockets (reverse proxies, monitoring, MQTT brokers) easily exceed this.  
Raising the limit is often a requirement, otherwise the operation can be compromised with some containers not properly functioning.

Check the current limit:
```sh
ulimit -n
ulimit -Hn
systemctl show -p DefaultLimitNOFILE
```
```sh
systemctl show <service> -p LimitNOFILE
$CR run --rm busybox sh -c 'ulimit -n'
```

Increase the limit (requires reboot):
```sh
sudo mkdir -p /etc/systemd/system.conf.d /etc/security/limits.d
printf '[Manager]\nDefaultLimitNOFILE=1000000\n' | sudo tee /etc/systemd/system.conf.d/99-nofile.conf
printf '* soft nofile 1000000\n* hard nofile 1000000\nroot soft nofile 1000000\nroot hard nofile 1000000\n' | sudo tee /etc/security/limits.d/99-nofile.conf
```

> [!WARNING]  
> [Docker Engine v29.0 (containerd v2.1.5)](https://docs.docker.com/engine/release-notes/29) changed the default open file descriptor limit for containers:  
> Containers now use systemd's default `LimitNOFILE` (soft limit), which is typically much lower (`1024` for Ubuntu) and
> may lead to issues with services that require a high limit (monitoring, proxies, databases).
