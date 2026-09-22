"""Use the challenge's unmodified validator; missing dependencies fail closed."""
import importlib.util
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CHALLENGE = ROOT.parent / 'ada-detection-challenge'
path = CHALLENGE / 'skills/validate-submission/scripts/validate_submission.py'
spec = importlib.util.spec_from_file_location('official_validator', path)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
source = ROOT / 'src/commit'
modules = CHALLENGE / 'dev/ada-gates/node_modules'
errors = validator.validate_structure(source)
if not errors:
    errors = validator.run_eslint(source, CHALLENGE / 'examples/miner_commit/eslint.config.mjs',
                                 CHALLENGE, runtime=([str(modules / '.bin/eslint')], modules))
if errors:
    print('\n'.join(errors), file=sys.stderr)
    raise SystemExit(1)
print('PASS official structure, exports, line limits, ESLint. No official score claimed.')
