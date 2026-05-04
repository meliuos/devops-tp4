import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from app import app


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


def test_index_returns_200(client):
    response = client.get('/')
    assert response.status_code == 200


def test_index_contains_app_name(client):
    response = client.get('/')
    data = response.get_json()
    assert 'app' in data
    assert data['app'] == 'devops-tp4-app'


def test_health_endpoint(client):
    response = client.get('/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'


def test_ready_endpoint(client):
    response = client.get('/ready')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'ready'


def test_get_items(client):
    response = client.get('/api/items')
    assert response.status_code == 200
    data = response.get_json()
    assert 'items' in data
    assert data['count'] == 3


def test_get_single_item(client):
    response = client.get('/api/items/1')
    assert response.status_code == 200
    data = response.get_json()
    assert data['id'] == 1
    assert data['name'] == 'Item Alpha'


def test_get_invalid_item(client):
    response = client.get('/api/items/999')
    assert response.status_code == 404
    data = response.get_json()
    assert 'error' in data


def test_metrics_endpoint(client):
    response = client.get('/metrics')
    assert response.status_code == 200
