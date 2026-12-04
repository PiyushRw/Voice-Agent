from pathlib import Path
from subprocess import run
import os
import sys

from fastapi import HTTPException
import pytest

from backend.api import auth


def test_keyed_workspace_accepts_configured_key(monkeypatch):
    monkeypatch.setattr(auth.config, 'ACCESS_KEY', 'synthetic-test-key')
    monkeypatch.setattr(auth.config, 'WORKSPACE_ACCESS', 'keyed')
    assert auth.authorized('synthetic-test-key') is None
    with pytest.raises(HTTPException) as exc:
        auth.authorized('')
    assert exc.value.status_code == 401


@pytest.mark.parametrize(('mode', 'shared', 'expected'), [
    ('demo', 'false', 'unconfigured'), ('demo', 'true', 'shared-demo'),
    ('live', 'true', 'unconfigured'),
])
def test_mode_requires_explicit_workspace_configuration(tmp_path, mode, shared, expected):
    env = {**os.environ, 'DATA_DIR': str(tmp_path), 'APP_ACCESS_KEY': '',
           'SALES_MODE': mode, 'ALLOW_SHARED_DEMO': shared}
    result = run([sys.executable, '-c',
                  'from backend.config import WORKSPACE_ACCESS, DATA, LIVE; '
                  'print(WORKSPACE_ACCESS, DATA.name, LIVE)'],
                 env=env, check=True, capture_output=True, text=True)
    dirname = 'shared-demo' if expected == 'shared-demo' else Path(tmp_path).name
    assert result.stdout.strip() == f'{expected} {dirname} False'
