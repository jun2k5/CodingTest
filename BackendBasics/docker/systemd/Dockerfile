FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends systemd systemd-sysv python3 nginx curl procps iproute2 dnsutils openssl logrotate sudo less ca-certificates tcpdump && rm -rf /var/lib/apt/lists/* \
 && systemctl disable nginx
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]
