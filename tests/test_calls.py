from fastapi.testclient import TestClient
import pytest

from backend import config, database, main
from backend.api import calls
from backend.agents import nodes


@pytest.fixture
def client(tmp_path, monkeypatch):
    from backend.agents import graph
    monkeypatch.setattr(database, 'DATA', tmp_path)
    monkeypatch.setattr(graph, 'DATA', tmp_path)
    monkeypatch.setattr(config, 'WORKSPACE_ACCESS', 'keyed')
    monkeypatch.setattr(config, 'ACCESS_KEY', 'synthetic-test-key')
    monkeypatch.setattr(calls, 'LIVE', True)
    graph.graph.cache_clear()
    database.init()

    yield TestClient(main.app, headers={'X-Demo-Key': 'synthetic-test-key'})
    graph.graph.cache_clear()


def test_text_stays_local_on_a_live_server(client, monkeypatch):
    def no_provider(*args):
        pytest.fail('Text demo must not call a provider')

    monkeypatch.setattr(nodes, 'ask', no_provider)
    monkeypatch.setattr(nodes, 'search', lambda text, *, use_semantic: [] if not use_semantic else no_provider())
    started = client.post('/api/calls', json={'voice': False}).json()
    assert started['mode'] == 'demo'
    assert started['processing'] == 'local-rules'
    response = client.post(f"/api/calls/{started['id']}/messages", json={'text': 'What is the pricing?'})
    assert response.status_code == 200
    assert response.json()['reply']


def test_end_returns_only_after_summary_and_is_idempotent(client):
    call_id = client.post('/api/calls', json={}).json()['id']
    assert client.post(f'/api/calls/{call_id}/end').json() == {'status': 'ended'}
    snapshot = client.get(f'/api/calls/{call_id}').json()
    assert snapshot['ended'] and snapshot['analysis']['summary']
    assert client.post(f'/api/calls/{call_id}/end').json() == {'status': 'already_ended'}
    assert client.get(f'/api/calls/{call_id}').json() == snapshot
    assert not database.add_message(call_id, 'assistant', 'late synthetic transcript item')
    assert client.get(f'/api/calls/{call_id}').json() == snapshot
