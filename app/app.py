from flask import Flask, jsonify, request
import time
import os
import logging
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REQUEST_COUNT = Counter(
    'app_request_count_total',
    'Total number of requests',
    ['method', 'endpoint', 'status']
)
REQUEST_LATENCY = Histogram(
    'app_request_latency_seconds',
    'Request latency in seconds',
    ['endpoint']
)

APP_VERSION = os.getenv('APP_VERSION', '1.0.0')
APP_NAME = 'devops-tp4-app'


@app.before_request
def start_timer():
    request.start_time = time.time()


@app.after_request
def record_metrics(response):
    latency = time.time() - request.start_time
    REQUEST_COUNT.labels(request.method, request.path, response.status_code).inc()
    REQUEST_LATENCY.labels(request.path).observe(latency)
    return response


@app.route('/')
def index():
    return jsonify({
        'app': APP_NAME,
        'version': APP_VERSION,
        'status': 'running',
        'message': 'DevOps TP4 - Pipeline CI/CD Complet'
    })


@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'timestamp': time.time()}), 200


@app.route('/ready')
def ready():
    return jsonify({'status': 'ready'}), 200


@app.route('/api/items', methods=['GET'])
def get_items():
    items = [
        {'id': 1, 'name': 'Item Alpha', 'value': 100},
        {'id': 2, 'name': 'Item Beta', 'value': 200},
        {'id': 3, 'name': 'Item Gamma', 'value': 300},
    ]
    return jsonify({'items': items, 'count': len(items)})


@app.route('/api/items/<int:item_id>', methods=['GET'])
def get_item(item_id):
    if item_id < 1 or item_id > 3:
        return jsonify({'error': 'Item not found'}), 404
    items = {
        1: {'id': 1, 'name': 'Item Alpha', 'value': 100},
        2: {'id': 2, 'name': 'Item Beta', 'value': 200},
        3: {'id': 3, 'name': 'Item Gamma', 'value': 300},
    }
    return jsonify(items[item_id])


@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
