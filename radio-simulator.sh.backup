#!/bin/bash

# Open5GS / UERANSIM GTP-U Network Simulator

set -euo pipefail

IFACE="br-ogs"
IFB="ifb0"

GNB_IP="10.33.33.1"
UPF_IP="10.33.33.11"

PREF="49152"

# Remove only the qdiscs managed by this simulator.
cleanup() {
    echo "[INFO] Removing radio simulation..."

    sudo tc qdisc del dev "$IFACE" ingress 2>/dev/null || true

    # Delete our HTB root qdisc if installed.
    if sudo tc qdisc show dev "$IFACE" | grep -q 'qdisc htb 1:'; then
        sudo tc qdisc del dev "$IFACE" root
    fi

    if ip link show "$IFB" >/dev/null 2>&1; then
        sudo tc qdisc del dev "$IFB" root 2>/dev/null || true
        sudo ip link delete "$IFB" 2>/dev/null || true
    fi

    echo "[OK] Network shaping removed."
}

# Install traffic shaping on an interface.
setup_htb() {
    local dev="$1"
    local rate="$2"
    local delay="$3"
    local jitter="$4"
    local loss="$5"

    sudo tc qdisc add dev "$dev" root handle 1: htb default 10

    sudo tc class add dev "$dev" parent 1: classid 1:10 \
        htb rate "$rate" ceil "$rate"

    sudo tc qdisc add dev "$dev" parent 1:10 handle 10: \
        netem delay "$delay" "$jitter" loss "$loss"
}

apply_profile() {
    local profile="$1"
    local rate delay jitter loss

    case "$profile" in

        normal)
            cleanup
            return
            ;;

        good)
            rate="50mbit"
            delay="10ms"
            jitter="2ms"
            loss="0%"
            ;;

        moderate)
            rate="10mbit"
            delay="40ms"
            jitter="10ms"
            loss="1%"
            ;;

        poor)
            rate="2mbit"
            delay="100ms"
            jitter="20ms"
            loss="3%"
            ;;

        very-poor)
            rate="512kbit"
            delay="200ms"
            jitter="40ms"
            loss="8%"
            ;;

        *)
            echo "Unknown profile: $profile"
            exit 1
            ;;
    esac

    echo "[INFO] Applying profile: $profile"

    # Remove previous simulator configuration.
    cleanup

    # Check that the bridge has no unrelated root qdisc.
    if ! sudo tc qdisc show dev "$IFACE" | grep -q 'qdisc noqueue'; then
        echo "[ERROR] $IFACE has an existing root qdisc."
        echo "Refusing to overwrite unrelated configuration."
        exit 1
    fi

    # Create IFB for shaping incoming traffic.
    if ip link show "$IFB" >/dev/null 2>&1; then
        echo "[ERROR] $IFB already exists. Refusing to modify it."
        exit 1
    fi

    sudo modprobe sch_netem
    sudo modprobe sch_htb
    sudo modprobe ifb numifbs=1

    sudo ip link add "$IFB" type ifb
    sudo ip link set "$IFB" up

    # UPLINK:
    # gNB -> UPF
    # Match outgoing GTP-U packets on br-ogs.

    sudo tc qdisc add dev "$IFACE" root handle 1: htb default 30

    sudo tc class add dev "$IFACE" parent 1: classid 1:10 \
        htb rate "$rate" ceil "$rate"

    sudo tc class add dev "$IFACE" parent 1: classid 1:30 \
        htb rate 1000mbit ceil 1000mbit

    sudo tc qdisc add dev "$IFACE" parent 1:10 handle 10: \
        netem delay "$delay" "$jitter" loss "$loss"

    sudo tc filter add dev "$IFACE" protocol ip parent 1: \
        pref "$PREF" flower \
        ip_proto udp \
        dst_ip "$UPF_IP" \
        dst_port 2152 \
        classid 1:10

    # DOWNLINK:
    # UPF -> gNB
    # Redirect incoming GTP-U traffic to IFB.

    sudo tc qdisc add dev "$IFACE" handle ffff: ingress

    sudo tc filter add dev "$IFACE" parent ffff: \
        protocol ip pref "$PREF" flower \
        ip_proto udp \
        src_ip "$UPF_IP" \
        dst_ip "$GNB_IP" \
        src_port 2152 \
        action mirred egress redirect dev "$IFB"

    # Apply identical impairment to redirected downlink traffic.
    setup_htb "$IFB" "$rate" "$delay" "$jitter" "$loss"

    echo
    echo "======================================"
    echo " RADIO SIMULATION ACTIVE"
    echo "======================================"
    echo "Profile:   $profile"
    echo "Bandwidth: $rate"
    echo "Latency:   $delay"
    echo "Jitter:    $jitter"
    echo "Loss:      $loss"
    echo "======================================"
}

show_status() {
    echo
    echo "========== BR-OGS =========="
    sudo tc -s qdisc show dev "$IFACE"
    sudo tc -s class show dev "$IFACE"
    sudo tc -s filter show dev "$IFACE" parent 1:
    sudo tc -s filter show dev "$IFACE" parent ffff:

    echo
    echo "========== IFB0 =========="
    if ip link show "$IFB" >/dev/null 2>&1; then
        sudo tc -s qdisc show dev "$IFB"
        sudo tc -s class show dev "$IFB"
    else
        echo "IFB not configured."
    fi
}

case "${1:-}" in
    normal|good|moderate|poor|very-poor)
        apply_profile "$1"
        ;;
    status)
        show_status
        ;;
    reset)
        cleanup
        ;;
    *)
        echo "Usage:"
        echo "  $0 normal"
        echo "  $0 good"
        echo "  $0 moderate"
        echo "  $0 poor"
        echo "  $0 very-poor"
        echo "  $0 status"
        echo "  $0 reset"
        exit 1
        ;;
esac
