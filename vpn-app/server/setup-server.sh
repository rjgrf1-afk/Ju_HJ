#!/usr/bin/env bash
# 개인 WireGuard 서버 설치 + 기기 추가 (Ubuntu / Debian)
#   sudo bash setup-server.sh 기기이름 [서버 공인 IP 또는 도메인]
# 첫 실행 때 서버를 설치하고, 이후에는 실행할 때마다 기기를 하나씩 추가한다.
set -euo pipefail
umask 077

NAME=${1:-phone}
HOST=${2:-}
PORT=51820
DIR=/etc/wireguard
CONF=$DIR/wg0.conf
CLIENTS=$DIR/clients

[[ $EUID -eq 0 ]] || { echo "sudo로 실행하세요" >&2; exit 1; }
[[ $NAME =~ ^[A-Za-z0-9_-]{1,32}$ ]] || { echo "기기 이름은 영문, 숫자, -, _ 만 쓸 수 있습니다" >&2; exit 1; }
[[ ! -e $CLIENTS/$NAME.conf ]] || { echo "'$NAME' 기기가 이미 있습니다. 설정 다시 보기: sudo qrencode -t ansiutf8 -r $CLIENTS/$NAME.conf" >&2; exit 1; }

apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq wireguard iptables iproute2 qrencode curl >/dev/null

[[ -n $HOST ]] || HOST=$(curl -4fsS --max-time 10 https://checkip.amazonaws.com) \
    || { echo "공인 IP를 찾지 못했습니다. 두 번째 값으로 직접 넣어주세요" >&2; exit 1; }

mkdir -p "$CLIENTS"
if [[ ! -e $CONF ]]; then
    WAN=$(ip -4 route show default | awk '{for (i = 1; i < NF; i++) if ($i == "dev") {print $(i + 1); exit}}')
    [[ -n $WAN ]] || { echo "인터넷에 연결된 네트워크 장치를 찾지 못했습니다" >&2; exit 1; }
    cat > "$CONF" <<EOF
[Interface]
Address = 10.66.0.1/24
ListenPort = $PORT
PrivateKey = $(wg genkey)
PostUp = iptables -I INPUT -p udp --dport $PORT -j ACCEPT; iptables -I FORWARD -i %i -o $WAN -j ACCEPT; iptables -I FORWARD -i $WAN -o %i -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT; iptables -t nat -A POSTROUTING -s 10.66.0.0/24 -o $WAN -j MASQUERADE
PostDown = iptables -D INPUT -p udp --dport $PORT -j ACCEPT; iptables -D FORWARD -i %i -o $WAN -j ACCEPT; iptables -D FORWARD -i $WAN -o %i -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT; iptables -t nat -D POSTROUTING -s 10.66.0.0/24 -o $WAN -j MASQUERADE
EOF
    echo 'net.ipv4.ip_forward = 1' > /etc/sysctl.d/99-personal-vpn.conf
    sysctl -q -p /etc/sysctl.d/99-personal-vpn.conf
fi

N=2
while grep -qF "AllowedIPs = 10.66.0.$N/32" "$CONF"; do N=$((N + 1)); done
[[ $N -le 254 ]] || { echo "더 추가할 수 있는 주소가 없습니다" >&2; exit 1; }

SERVER_PUB=$(awk -F' = ' '$1 == "PrivateKey" {print $2; exit}' "$CONF" | wg pubkey)
KEY=$(wg genkey)
PUB=$(wg pubkey <<< "$KEY")
PSK=$(wg genpsk)

cat >> "$CONF" <<EOF

# $NAME
[Peer]
PublicKey = $PUB
PresharedKey = $PSK
AllowedIPs = 10.66.0.$N/32
EOF

# ::/0 도 터널로 보내 IPv6로 실제 위치가 새는 것을 막는다 (서버는 IPv4만 중계)
cat > "$CLIENTS/$NAME.conf" <<EOF
[Interface]
PrivateKey = $KEY
Address = 10.66.0.$N/32, fd66::$N/128
DNS = 1.1.1.1, 8.8.8.8
MTU = 1280

[Peer]
PublicKey = $SERVER_PUB
PresharedKey = $PSK
Endpoint = $HOST:$PORT
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
EOF

systemctl enable -q wg-quick@wg0
systemctl restart wg-quick@wg0

qrencode -t ansiutf8 -r "$CLIENTS/$NAME.conf"
echo "앱에서 위 QR 코드를 스캔하세요. (설정 파일: $CLIENTS/$NAME.conf)"
echo "QR 코드와 설정 파일은 비밀번호와 같으니 다른 사람에게 보여주지 마세요."
echo "클라우드 서버라면 관리 화면의 방화벽에서 UDP $PORT 포트도 열어야 합니다."
