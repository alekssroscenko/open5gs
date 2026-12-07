from prometheus_client import start_http_server, Gauge
import subprocess
import time

rx_bytes = Gauge(
    'upf_interface_rx_bytes_total',
    'Total bytes received by UPF'
)

tx_bytes = Gauge(
    'upf_interface_tx_bytes_total',
    'Total bytes transmitted by UPF'
)

rx_packets = Gauge(
    'upf_interface_rx_packets_total',
    'Total packets received by UPF'
)

tx_packets = Gauge(
    'upf_interface_tx_packets_total',
    'Total packets transmitted by UPF'
)

rx_errors = Gauge(
    'upf_interface_rx_errors_total',
    'Total RX errors'
)

tx_errors = Gauge(
    'upf_interface_tx_errors_total',
    'Total TX errors'
)

rx_dropped = Gauge(
    'upf_interface_rx_dropped_total',
    'Total RX dropped packets'
)

tx_dropped = Gauge(
    'upf_interface_tx_dropped_total',
    'Total TX dropped packets'
)

def read_stat(name):
    cmd = [
        'docker', 'exec', 'upf',
        'cat', f'/sys/class/net/eth0/statistics/{name}'
    ]

    return int(subprocess.check_output(cmd).decode().strip())


def collect():
    rx_bytes.set(read_stat('rx_bytes'))
    tx_bytes.set(read_stat('tx_bytes'))

    rx_packets.set(read_stat('rx_packets'))
    tx_packets.set(read_stat('tx_packets'))

    rx_errors.set(read_stat('rx_errors'))
    tx_errors.set(read_stat('tx_errors'))

    rx_dropped.set(read_stat('rx_dropped'))
    tx_dropped.set(read_stat('tx_dropped'))


if __name__ == '__main__':

    start_http_server(9101)

    print("UPF exporter running on port 9101")

    while True:
        try:
            collect()
        except Exception as e:
            print("Collection error:", e)

        time.sleep(2)
