"""Serve immutable detector files through the ADA miner contract."""
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel, Field

NAMES = ('ads_power', 'dolphin_anty', 'gologin', 'headless', 'multilogin', 'octo')
ROOT = Path(__file__).resolve().parent / 'commit'

class MinerInput(BaseModel):
    random_val: str | None = Field(default=None, min_length=4, max_length=64)

class CommitFile(BaseModel):
    file_name: str
    content: str

class MinerOutput(BaseModel):
    commit_files: list[CommitFile]


def read_commit() -> list[CommitFile]:
    expected = {name + '.js' for name in NAMES}
    if {path.name for path in ROOT.glob('*.js')} != expected:
        raise RuntimeError('Unexpected detector file set')
    result = []
    for name in sorted(expected):
        content = (ROOT / name).read_text(encoding='utf-8')
        if not content.strip() or len(content.splitlines()) > 500:
            raise RuntimeError('Invalid detector length: ' + name)
        result.append(CommitFile(file_name=name, content=content))
    return result

COMMIT = read_commit()
app = FastAPI()

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.post('/solve', response_model=MinerOutput)
def solve(request: MinerInput):
    return MinerOutput(commit_files=COMMIT)
