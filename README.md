# ADA-challenge-mine — v0.2 Improvement Candidate

Historical development report dated 2026-09-20 UTC. Detection paths and control conditions missing from v0.1 were restored while preserving performance. Both implementations returned the expected results in 18 paired Linux observations against 505/U15, totaling 36 records. These observations do not establish an official score improvement or correct behavior under every configuration.

## Changes

| Detector | Main v0.2 changes |
|---|---|
| AdsPower | Distinguishes RTC host filtering from nonempty replacement. Checks events, additional fields, constructor/setConfiguration/close behavior. Restores parent/child transforms, Range, repeated and serialized coordinates, invalid/lost WebGL contexts, and offline phase-return contracts. |
| Dolphin | Tests integer baselines, fractional X/Y/combined translations, return to integer coordinates, Range, repeated reads, serialization, and offsets. Waits for iframe readiness. Restores repeated completed ICE-event counts as supporting evidence. |
| GoLogin | Prioritizes its own Intl timezone contradictions. Independently checks phase-return conditions at both a-rate and k-rate. Does not call other product detectors. Combines ICE counts with separate Intl contradictions instead of relying on counts alone. |
| Multilogin | Uses adaptive 16/32/64/128 measurements with before/after controls. Preserves measurement thresholds comparable to 505 to detect fast patches. Checks the time budget after measurement. |
| Octo | Adds two negative-coordinate cases to 16 zero/nonzero combinations. Restores controls for legacy input, movement, prototype getters, and repeated reads. |
| Mode | Restores headed correction for pending notification permission. Observes the print lifecycle and checks document, frame, and URL cleanup. Does not permanently cache failed observations. |

Device IDs, renderer strings, and audio hashes are neither stored nor transmitted. Graphics checks compare null contracts before extension activation and after context loss, plus explicitly assigned clear-color state. Audio checks evaluate inverse-operation, mute, and zero-input contracts in an owned offline graph. Standard API values or event counts alone cannot guarantee product invariance.

## Observed Validation Coverage

| Target | 505/candidate pairs | Result |
|---|---:|---|
| AdsPower | 4 | Three headed and one headless; only the expected product returned true. |
| Dolphin | 2 | One headed and one headless; only the expected product returned true. |
| GoLogin | 2 | One headed and one headless; only the expected product returned true. |
| Multilogin | 2 | One headed and one headless; only the expected product returned true. |
| Octo | 2 | One headed and one headless; only the expected product returned true. |
| Chrome 150/152/153 | 6 | Headed and headless for each version; all five product detectors returned false. |

All 18 pairs matched the requested mode. URL and iframe cleanup completed without exceptions or product collisions. Results are tied to the SHA-256 hashes of the final six files. Commercial-browser modes were compared against API requests; process flags were not independently inspected. Chrome modes were verified using launch arguments.

Dolphin was launched on the VPS with --no-sandbox only for an empty test profile, which was closed and deleted afterward. Existing profiles were not modified. The host OS was Linux, although some commercial profiles impersonated other operating systems. GoLogin was tested on a data page because HTTP navigation was restricted. These were not tests by 18 independent users or manual human validation.

In the final paired Multilogin observations using the same profile, detector durations for 505/candidate were 4691/124 ms in headed mode and 3046/45 ms in headless mode. These two observations do not establish a universal speedup or score improvement.

Structure, exports, the 500-line limit, and ESLint passed. Sixteen JavaScript regression tests and one server API contract test passed. Regression tests cover v0.1 RTC overclassification, missed fast getters, acceptance of over-budget evidence, and a simulated false positive from 505's ICE-count-only GoLogin rule.

## Remaining Validation and Limitations

The following statements describe the development stage reported above, not a live subnet status report.

- Official scoring and official similarity checks had not been run at this stage. `releaseQualified=false`.
- Manual Chrome validation by a human had not been completed. Automated ordinary Chrome controls are not human validation.
- Windows/macOS execution and the private validator's profile/version distribution had not been validated.
- GoLogin deliberately does not classify profiles as positive based solely on matching ICE counts. Its detection set is not guaranteed to match 505 for every input. Accepting weak evidence without additional support risks human-gate false positives.
- Dolphin's supporting ICE-count evidence depends on network and profile settings and needs broader Chrome and product coverage.
- JavaScript cannot forcibly interrupt a synchronous getter while it is running. Over-budget evidence is discarded after it returns.
- Not every policy, extension, or abnormal-load condition affecting print/Notification behavior has been addressed.
- Docker access failed because an existing session had not picked up group membership. Using `sg docker` resolved it. The linux/amd64 build of `ada-challenge-mine:0.2` and live container contract checks were completed. Official scoring and manual human validation are separate.

## Source Independence and Attribution

The work references 505 hypotheses involving RTC, rectangles, events, timing, printing, offline phase behavior, and graphics contexts. It does not claim clean-room development or independent invention of every signal. Contributions include Intl contradictions, adaptive measurement, combined controls, and counterexample-driven conditions. Renaming variables, obfuscation, or adding meaningless code does not establish passage of similarity checks.

Local normalized token 7-gram Jaccard values were approximately 0.126–0.339 per file. Restoring functionality increased some overlap metrics relative to v0.1. These values are not official similarity scores and cannot be compared with official thresholds. See `reports/source-overlap.json` where available in the research workspace.

## Artifacts

The following inventory describes the original local research workspace. Some research reports, historical versions, and large archives are intentionally excluded from this GitHub snapshot.

- `src/commit/`: the six submission source files.
- `submission.zip`: exactly six JavaScript files; not a Docker image.
- `ada-challenge-mine-0.2-linux-amd64.docker.tar.gz`: local archive of the built Docker image.
- `reports/container-review-ko.md`: historical local Docker diagnosis and image review.
- `candidate-source.tar.gz`: historical server, source, validation reports, and reproduction tools, excluding account tokens, real profile IDs, and private execution logs.
- `reports/upgrade-v02-ko.md`: historical detailed changes, decisions, and remaining work.
- `reports/paired-v02.json`: final comparison with 505.
- `reports/verification.json`: final hashes, observations, and limitations.
- `versions/v0.1/`: preserved previous candidate.
- `reports/comparison-505-ko.md` and `comparison-probes.*`: historical v0.1 analysis, not a list of current v0.2 defects.

## Running Validation

```sh
python3 tools/validate.py
node --test tests/detectors.test.mjs
.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
python3 tools/matrix-v02.py
python3 tools/summarize-v02.py
node tools/source-audit.mjs
python3 tools/package.py
```

Development tools depend on sibling challenge/505 directories and this VPS's SDKs, libraries, and secret environment configuration. The submission server itself does not depend on those directories or account tokens. Running the real-product matrix temporarily creates and removes an empty Dolphin profile. Tools operate within the existing authorized scope of paid accounts.

## Docker Build and Review

The base-image digest and 15 runtime dependency versions are pinned. The default user is UID/GID 10001, and a healthcheck is included. The build context permits only the server, six JavaScript files, and dependency lock files.

```sh
sg docker -c 'docker build --platform linux/amd64 -t ada-challenge-mine:0.2 .'
python3 tools/container-check.py ada-challenge-mine:0.2
sg docker -c 'docker load -i ada-challenge-mine-0.2-linux-amd64.docker.tar.gz'
```

If direct Docker calls fail with permission errors in an existing terminal, use `sg docker` or log in again to apply previously granted group membership. Socket permissions do not need to be relaxed. Temporary review containers were removed; the image remains local. This does not establish a registry push or completed official scoring.

## Local Scoring Connection Guards

`python3 tools/local-score.py --chrome-controls` pins GoLogin's connection address to localhost and requires real-browser preflight checks in both modes before scoring. Port conflicts, concurrent runs, browser launch failures, forwarder termination, and missing results are not accepted as valid scores. Inspect `scoreValid` and `usableScore`; do not treat a failed run's `/results.final_score` alone as a valid score. `--chrome-controls` runs automated ordinary Chrome controls rather than manual human sessions.

Guard regression tests: `python3 tests/test_score_guard.py`. Historical behavior and evidence of blocked failures are documented in the local research report `reports/recurrence-prevention-ko.md`.

## Repository Language

All source code, comments, documentation, and future repository contributions must be written in English.
