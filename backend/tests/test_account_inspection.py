"""Focused security and static-analysis checks. No real keys, model calls or ingested execution."""
import asyncio
import json
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest

from backend.account_keys import account_settings, keys_for, save_key
from backend.inspection import inspect_sources, inspectable
from backend.main import create_app
from backend.model_settings import effective_settings
from backend.repository import source_record
from backend.router import RouterProvider
from backend.storage import Store
from backend.tests.test_repair import settings, completed_run
from backend.tests.test_repair import PipelineProvider
from backend.tests.test_workflow import REQUEST
from backend.worker import Worker
from backend.storage import digest
from backend.evidence_verifier import evaluate


def test_account_keys_isolated_encrypted_filtered_and_operator_never_fallback(settings):
    settings.auth_mode = 'password'
    settings.groq_api_key = SecretStr('unit-only-operator-key')
    app = create_app(settings, start_worker=False)
    with TestClient(app) as one, TestClient(app) as two:
        for client, email in ((one, 'first@example.test'), (two, 'second@example.test')):
            assert client.post('/api/auth/register', json={'email': email, 'password': 'unit-test-password-123', 'display_name': 'Test Person'}).status_code in {200, 201}
        first_uid = one.get('/api/auth/me').json()['uid']
        second_uid = two.get('/api/auth/me').json()['uid']
        assert not account_settings(app.state.store, settings, first_uid).model_ready
        key = 'unit-only-first-account-key'
        response = one.put('/api/model-keys/groq', json={'key': key})
        assert response.status_code == 200 and key not in response.text
        assert not next(p for p in two.get('/api/model-keys').json()['providers'] if p['provider'] == 'groq')['configured']
        for response in (one.get('/api/preferences'), one.put('/api/preferences', json={'notify_completed': False}), one.get('/api/model-options')):
            assert key not in response.text and '_model_credentials' not in response.text
        selected = effective_settings(account_settings(app.state.store, settings, first_uid), app.state.store.preferences(first_uid)['model_routing'])
        assert RouterProvider(selected).selection('diagnosis')[-1] == key
        assert RouterProvider(selected).selection('review')[-1] == key
        assert not account_settings(app.state.store, settings, second_uid).model_ready
        assert key not in json.dumps(app.state.store.preferences(first_uid))
        # Copying ciphertext between users cannot grant access to another user's key.
        app.state.store.preferences(second_uid, {'_model_credentials': app.state.store.preferences(first_uid)['_model_credentials']})
        with pytest.raises(ValueError, match='Saved AI keys'):
            keys_for(app.state.store, settings, second_uid)
        assert one.delete('/api/model-keys/groq').status_code == 200
        assert not account_settings(app.state.store, settings, first_uid).model_ready


def test_first_key_can_select_its_provider_without_operator_reviewer(settings):
    store = Store(settings.database_path); store.initialize()
    settings.provider = 'groq'; settings.reviewer_provider = 'groq'
    save_key(store, settings, 'person', 'gemini', 'unit-only-gemini-key')
    choice = store.preferences('person')['model_routing']
    assert choice['provider'] == choice['reviewer_provider'] == 'gemini'
    assert account_settings(store, settings, 'person').model_api_key.get_secret_value() == ''


def test_recursive_polyglot_findings_include_real_lines_and_not_external_imports():
    files = [source_record('src/team/nested/bad.py', 'from team.missing import x\nimport requests\n'),
             source_record('src/team/ok.py', 'x = 1\n'),
             source_record('web/nested/app.ts', "import x from './missing';\nimport y from '../shared.js';\n"),
             source_record('web/shared.ts', 'export default 1;'),
             source_record('docs/nested/readme.md', '[missing](wrong.md)\n[external](https://example.com)\n'),
             source_record('deep/bad.py', 'def nope(:\n')]
    report = inspect_sources(files, [f['path'] for f in files])
    rules = {f['rule'] for f in report['findings']}
    assert rules == {'local-import-target', 'relative-js-import', 'relative-document-link', 'python-syntax'}
    assert len(report['findings']) == 4
    assert all(f['line'] == 1 for f in report['findings'])
    assert report['execution'] == 'NOT_RUN'
    assert inspectable('deep/folder/program.exoticlanguage') and not inspectable('secrets/service-account.json')
    assert not inspectable('node_modules/a/index.js') and not inspectable('a/private.key')


def test_automatic_mode_records_request_without_calling_model(settings):
    app = create_app(settings, start_worker=False)
    with TestClient(app) as client:
        client.headers['Authorization'] = 'Bearer ' + settings.dev_token.get_secret_value()
        result = client.post('/api/runs', json={'source': 'github', 'repository': 'owner/repo', 'inspection_mode': 'automatic',
            'title': 'Automatic source inspection', 'description': 'Find source defects with evidence and report uncertainty.', 'expected': 'Find concrete supported issues.'})
        assert result.status_code == 201
        assert result.json()['artifacts']['inspection_request']['data']['mode'] == 'automatic'


def test_another_language_passing_cannot_verify_an_untested_changed_profile(settings):
    _, run, _, _ = completed_run(settings)
    evidence = run['artifacts']['tests']
    evidence['data']['profiles'] = ['python', 'javascript']
    evidence['data']['stdout'] = json.dumps([{'profile': 'python', 'counts': {'tests': 0, 'skipped': 0}},
                                           {'profile': 'javascript', 'counts': {'tests': 8, 'skipped': 0}}])
    evidence['sha256'] = digest(evidence['data'])
    assert evaluate(run)[0] == 'PARTIALLY_VERIFIED'


def test_automatic_discovery_can_stop_without_inventing_a_repair(settings):
    class NoCandidate(PipelineProvider):
        async def generate(self, stage, context, schema):
            assert stage == 'discovery'
            return schema(summary='No supported defect established by this isolated test double.', candidate=None), {}
    store = Store(settings.database_path); store.initialize()
    run_id = store.create(REQUEST)
    store.artifact(run_id, 'inspection_request', {'mode': 'automatic'})
    asyncio.run(Worker(store, settings, provider=NoCandidate()).process(run_id))
    run = store.get(run_id)
    assert run['state'] == 'FAILED' and 'no supported repair target' in run['error']
    assert 'plan' not in run['artifacts'] and 'tests' not in run['artifacts'] and 'patch' not in run['artifacts']
