"""
Basic monitoring helper for Phase 4.
- Writes a simple heartbeat to logs/monitoring.log
- Shows how to emit custom Prometheus metrics
"""
import os
import time

from prometheus_client import CollectorRegistry, Gauge, push_to_gateway

LOG_PATH = 'logs/monitoring.log'


def heartbeat():
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, 'a') as f:
        f.write(f'heartbeat: {time.time()}\n')


def push_metric(gateway='http://localhost:9091', job='medtwin_heartbeat'):
    registry = CollectorRegistry()
    g = Gauge('medtwin_heartbeat_timestamp', 'Last heartbeat timestamp', registry=registry)
    g.set_to_current_time()
    try:
        push_to_gateway(gateway, job=job, registry=registry)
    except Exception as e:
        print('Failed to push to gateway:', e)


if __name__ == '__main__':
    heartbeat()
    print('Wrote heartbeat to', LOG_PATH)
