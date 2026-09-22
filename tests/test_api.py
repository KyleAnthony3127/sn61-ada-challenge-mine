from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest import TestCase
from fastapi.testclient import TestClient
ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('candidate_app', ROOT / 'src/app.py')
module = module_from_spec(spec)
spec.loader.exec_module(module)

class SubmissionAPI(TestCase):
    def test_serves_exact_files(self):
        with TestClient(module.app) as client:
            self.assertEqual(client.get('/health').json(), {'status': 'ok'})
            response = client.post('/solve', json={'random_val': 'test1234'})
            self.assertEqual(response.status_code, 200)
            files = response.json()['commit_files']
            self.assertEqual(len(files), 6)
            self.assertEqual(len({f['file_name'] for f in files}), 6)
            for item in files:
                self.assertEqual(item['content'], (ROOT/'src/commit'/item['file_name']).read_text())
            self.assertEqual(client.post('/solve', json={'random_val': 'x'}).status_code, 422)
