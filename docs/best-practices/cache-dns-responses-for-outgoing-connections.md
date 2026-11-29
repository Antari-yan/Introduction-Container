# Cache DNS responses for outgoing connections
For outgoing connections when using `DNS names` repeated DNS queries are done,
because the responses usually are not stored properly.  
This can flood `DNS servers` which should be avoided.

Here is an example for `Docker` to use the host's `systemd-resolved`:
  - Get the `docker0` network IP: `ip a s` (default: `172.17.0.1`)
  - Create the following configuration in `/etc/systemd/resolved.conf.d/docker-dns-cache.conf` (owner `root`, file permission `644`):
    ```ini
    [Resolve]
      Cache=yes
      DNSStubListenerExtra=<docker0-IP>
    ```
  - Restart the `systemd-resolved` service:
    ```sh
    sudo systemctl restart systemd-resolved.service
    ```
  - Point the containers at it in `/etc/docker/daemon.json` and restart Docker:
    ```json
    { "dns": ["<docker0-IP>"] }
    ```
    ```sh
    sudo systemctl restart docker
    ```
