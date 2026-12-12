"""Isolated publication policy tests. No live GitHub writes or model calls."""
import asyncio
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import pytest
from fastapi.testclient import TestClient
from backend.integrations import GitHub
from backend.main import create_app
from backend.publication import publication_policy, publish, publish_if_authorized
from backend.storage import Conflict, digest
from backend.sqlite_approval_store import SqliteApprovalStore
from backend.tests.test_repair import settings, completed_run
from backend.tests.test_repair import PipelineProvider
from backend.repository import fixture_index
from backend.worker import Worker


def test_download_still_requires_matching_verified_proof(settings):
    store, run, _, _ = completed_run(settings)
    with pytest.raises(Conflict):
        asyncio.run(publish(store, settings, run, '0' * 64, 'download'))
    result = asyncio.run(publish(store, settings, run, run['artifacts']['proof']['sha256'], 'download'))
    assert result['state'] == 'COMPLETED' and result['artifacts']['release']['data']['external_changes'] is False
    with pytest.raises(Conflict):
        asyncio.run(publish(store, settings, result, run['artifacts']['proof']['sha256'], 'download'))


def test_automatic_publication_needs_exact_owner_source_and_plan_consent(settings):
    store, run, _, _ = completed_run(settings)
    call = AsyncMock()
    with patch('backend.publication.publish', call):
        asyncio.run(publish_if_authorized(store, settings, run['id']))
        call.assert_not_called()
        policy = publication_policy(run, run['owner_uid'], 'merge')
        store.artifact(run['id'], 'publication_policy', policy)
        asyncio.run(publish_if_authorized(store, settings, run['id']))
        call.assert_not_called()
        consented = store.get(run['id'])
        consented['approval']['publication_policy_hash'] = digest(policy)
        bound = SimpleNamespace(get=lambda _: consented, note=lambda *_: None)
        asyncio.run(publish_if_authorized(bound, settings, run['id']))
        assert call.call_args.args[-1] == 'github_merge'
    changed = deepcopy(consented)
    changed['branch'] = 'different-target'
    fake = SimpleNamespace(get=lambda _: changed, note=lambda *_: None)
    with patch('backend.publication.publish', AsyncMock()) as blocked:
        asyncio.run(publish_if_authorized(fake, settings, run['id']))
        blocked.assert_not_called()


def test_losing_automatic_approval_leaves_manual_consent_intact(settings):
    _, run, _, _ = completed_run(settings)
    store = SqliteApprovalStore(settings.database_path)
    policy = publication_policy(run, run['owner_uid'], 'merge')
    with pytest.raises(Conflict):
        store.approve(run['id'], policy['plan_hash'], policy)
    stored = store.get(run['id'])
    assert stored['approval']['publication_policy_hash'] is None
    assert 'publication_policy' not in stored['artifacts']


@pytest.mark.parametrize('block', ['protected', 'moved', 'failed', 'rules', 'too_many'])
def test_merge_blocks_stale_protected_failed_or_unbounded_checks(settings, block):
    github = GitHub(None, settings)
    github.token = lambda _: 'unit-test-only'
    writes = []
    async def request(token, method, path, payload=None):
        if method != 'GET':
            writes.append((method, path, payload))
        if '/branches/' in path and '/rules/' not in path:
            return {'commit': {'sha': 'b' * 40 if block == 'moved' else 'a' * 40}, 'protected': block == 'protected'}
        if '/rules/' in path:
            return [{'type': 'pull_request'}] if block == 'rules' else []
        if '/status?' in path:
            return {'state': 'failure' if block == 'failed' else 'pending', 'total_count': 101 if block == 'too_many' else 0}
        if '/check-runs?' in path:
            return {'total_count': 0, 'check_runs': []}
        raise AssertionError('Unexpected request')
    github.request = request
    run = {'owner_uid': 'owner', 'repository': 'owner/repo', 'branch': 'main', 'artifacts': {'patch': {'data': {'source_revision': 'a' * 40}}}}
    result = asyncio.run(github.merge_verified(run, {'commit': 'c' * 40}))
    assert not result['merged'] and result['merge_blocked'] and not writes


def test_merge_only_fast_forwards_exact_verified_commit_without_force(settings):
    github = GitHub(None, settings)
    github.token = lambda _: 'unit-test-only'
    writes = []
    async def request(token, method, path, payload=None):
        if method == 'PATCH':
            writes.append(payload)
            return {'object': {'sha': payload['sha']}}
        if '/rules/' in path:
            return []
        if '/branches/' in path:
            return {'commit': {'sha': 'a' * 40}, 'protected': False}
        if '/status?' in path:
            return {'state': 'pending', 'total_count': 0}
        return {'total_count': 1, 'check_runs': [{'status': 'completed', 'conclusion': 'success'}]}
    github.request = request
    run = {'owner_uid': 'owner', 'repository': 'owner/repo', 'branch': 'main', 'artifacts': {'patch': {'data': {'source_revision': 'a' * 40}}}}
    result = asyncio.run(github.merge_verified(run, {'commit': 'c' * 40}))
    assert result['merged'] and writes == [{'sha': 'c' * 40, 'force': False}]


def test_profile_is_validated_owner_scoped_and_cannot_change_verified_email(settings):
    settings.auth_mode = 'password'
    settings.demo_enabled = False
    app = create_app(settings, start_worker=False)
    with TestClient(app) as first, TestClient(app) as second:
        for client, email in ((first, 'one@example.test'), (second, 'two@example.test')):
            assert client.post('/api/auth/register', json={'email': email, 'password': 'unit-test-password-123', 'display_name': 'Test User'}).status_code in {200, 201}
        response = first.put('/api/profile', json={'full_name': ' Person One ', 'organization_name': ' Team One ', 'role': 'Developer', 'email': 'spoofed@example.test'})
        assert response.status_code == 200
        assert response.json()['email'] == 'one@example.test'
        assert response.json()['organization_name'] == 'Team One'
        assert second.get('/api/profile').json()['organization_name'] == ''
        assert first.put('/api/profile', json={'full_name': '  ', 'organization_name': '  '}).status_code == 422
        first.put('/api/preferences', json={'notify_completed': False})
        assert first.get('/api/profile').json()['organization_name'] == 'Team One'


def test_plan_publication_consent_is_recorded_before_execution_and_cannot_replay(settings):
    settings.allow_github_release = True
    app = create_app(settings, start_worker=False)
    with TestClient(app) as client:
        client.headers['Authorization'] = 'Bearer ' + settings.dev_token.get_secret_value()
        run = client.post('/api/runs', json={'source': 'github', 'repository': 'owner/demo', 'branch': 'main',
            'title': 'Discount incorrectly subtracts a fixed amount', 'description': 'A 200 basket with ten percent discount returns 190.', 'expected': 'The total should be 180.'}).json()
        worker = Worker(app.state.store, settings, provider=PipelineProvider())
        with patch.object(worker, 'index_github', AsyncMock(return_value=fixture_index())):
            asyncio.run(worker.process(run['id']))
        plan = app.state.store.get(run['id'])['artifacts']['plan']['sha256']
        body = {'plan_hash': plan, 'publication_mode': 'merge'}
        assert client.post('/api/runs/' + run['id'] + '/approve', json=body).status_code == 409
        assert 'publication_policy' not in app.state.store.get(run['id'])['artifacts']
        with patch.object(GitHub, 'token', return_value='unit-test-only'):
            response = client.post('/api/runs/' + run['id'] + '/approve', json=body)
        assert response.status_code == 200
        policy = response.json()['artifacts']['publication_policy']['data']
        assert policy['mode'] == 'merge' and policy['repository'] == 'owner/demo' and policy['plan_hash'] == plan
        assert response.json()['approval']['publication_policy_hash'] == digest(policy)
        assert client.post('/api/runs/' + run['id'] + '/approve', json=body).status_code == 409
