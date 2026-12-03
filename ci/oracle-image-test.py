#!/usr/bin/env python3
"""The oracle image comes from the cache when it can, is built and saved
when it cannot, and a package-mirror failure during the build is reported
as a fetch failure (status 75), never as a gate verdict."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]

FAKE = '''#!/bin/sh
echo "$*" >> "$FAKE_LOG"
case "$1" in
  load) [ "$FAKE_MODE" = badload ] && { echo 'open: invalid tar header' >&2; exit 1; }; exit 0 ;;
  image) exit 0 ;;
  save) shift; [ "$1" = -o ] && echo image > "$2"; exit 0 ;;
  build)
    case "$FAKE_MODE" in
      fetch) echo '#9 E: Failed to fetch http://snapshot.ubuntu.com/x.deb 503 Service Unavailable'
             echo '#9 FETCH-FAILURE package mirror: apt-get install failed 5 times' ; exit 1 ;;
      broken) echo '#4 ERROR: failed to solve: dockerfile parse error' ; exit 1 ;;
      *) echo '#10 DONE' ; exit 0 ;;
    esac ;;
esac
exit 2
'''


class OracleImage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)
        (self.dir / 'bin').mkdir()
        fake = self.dir / 'bin/docker'
        fake.write_text(FAKE)
        fake.chmod(0o755)
        self.cache = self.dir / 'cache'
        self.log = self.dir / 'calls'

    def run_image(self, mode='ok'):
        env = dict(PATH=str(self.dir / 'bin') + ':/usr/bin:/bin', FAKE_LOG=str(self.log), FAKE_MODE=mode)
        p = subprocess.run(['python3', '-I', str(ROOT / 'ci/oracle-image'), '--cache', str(self.cache)],
                           cwd=ROOT, env=env, capture_output=True, text=True)
        calls = [line.split()[0] for line in self.log.read_text().splitlines()] if self.log.exists() else []
        return p, calls

    def test_cached_image_is_loaded_not_built(self):
        self.cache.mkdir()
        (self.cache / 'oracle-image.tar').write_text('image')
        p, calls = self.run_image()
        self.assertEqual(p.returncode, 0)
        self.assertIn('load', calls)
        self.assertNotIn('build', calls)

    def test_missing_cache_builds_and_saves(self):
        p, calls = self.run_image()
        self.assertEqual(p.returncode, 0)
        self.assertEqual([c for c in calls if c in ('build', 'save')], ['build', 'save'])
        self.assertTrue((self.cache / 'oracle-image.tar').is_file())

    def test_mirror_failure_is_a_fetch_failure(self):
        p, calls = self.run_image('fetch')
        self.assertEqual(p.returncode, 75)
        self.assertIn('FETCH-FAILURE oracle image', p.stdout)
        self.assertIn('::error title=Package mirror fetch failure::', p.stdout)
        self.assertIn('not a gate verdict', p.stdout)
        self.assertNotIn('save', calls)
        self.assertFalse((self.cache / 'oracle-image.tar').exists())

    def test_other_build_failure_is_not_called_a_fetch(self):
        p, calls = self.run_image('broken')
        self.assertEqual(p.returncode, 1)
        self.assertIn('FAIL oracle-image', p.stdout)
        self.assertNotIn('FETCH-FAILURE oracle image', p.stdout)

    def test_unreadable_cache_falls_back_to_a_build(self):
        self.cache.mkdir()
        (self.cache / 'oracle-image.tar').write_text('torn')
        p, calls = self.run_image('badload')
        self.assertEqual(p.returncode, 0)
        self.assertEqual([c for c in calls if c in ('load', 'build', 'save')], ['load', 'build', 'save'])


# Time the image step needs beyond the fetch ladder: the base image, the local
# install from already fetched archives, the layer export and the cache save.
BUILD_ALLOWANCE = 750
# Time the Linux job needs after the image step: staging (45 s measured),
# the gate (37 s measured), the cache and artifact uploads, with margin.
REST_ALLOWANCE_MINUTES = 30


def ladder_worst_case():
    """Seconds the ci/Containerfile fetch ladder can take before it gives up."""
    import re
    retry = (ROOT / 'ci/apt-retry').read_text()
    delay = int(re.search(r'delay=\$\{APT_RETRY_DELAY:-(\d+)\}', retry).group(1))
    recipe = (ROOT / 'ci/Containerfile').read_text()
    wrapped = re.findall(r'apt-retry (\d+) timeout --kill-after=(\d+) (\d+) apt-get', recipe)
    total = 0
    for attempts, kill, limit in wrapped:
        n = int(attempts)
        total += n * (int(limit) + int(kill)) + delay * n * (n - 1) // 2
    return total, wrapped, recipe


def minutes(lines, start, stop):
    for line in lines[start:stop]:
        if line.strip().startswith('timeout-minutes:'):
            return int(line.split(':', 1)[1])
    return None


class FetchBudget(unittest.TestCase):
    def test_every_fetch_is_bounded(self):
        total, wrapped, recipe = ladder_worst_case()
        self.assertEqual(len(wrapped), 3, 'update, package fetch and pinned-package download are each bounded')
        bare = recipe.count('apt-get') - len(wrapped)
        self.assertEqual(bare, 1, 'only the offline install runs apt-get unbounded')
        self.assertIn('install --no-download', recipe)

    def test_step_budget_covers_the_ladder(self):
        total, _, _ = ladder_worst_case()
        lines = (ROOT / '.github/workflows/ci.yml').read_text().splitlines()
        run = next(i for i, l in enumerate(lines) if 'python3 -I ci/oracle-image' in l)
        start = max(i for i in range(run) if lines[i].startswith('      - '))
        step = minutes(lines, start, run + 1)
        self.assertIsNotNone(step, 'the image step has its own timeout-minutes')
        self.assertGreaterEqual(step * 60, total + BUILD_ALLOWANCE,
                                'the image step outlasts the ladder, so the ladder ends by its fetch failure')
        job = next(i for i, l in enumerate(lines) if l == '  linux:')
        steps = next(i for i in range(job, len(lines)) if lines[i] == '    steps:')
        self.assertGreaterEqual(minutes(lines, job, steps), step + REST_ALLOWANCE_MINUTES)


if __name__ == '__main__':
    suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(OracleImage), unittest.defaultTestLoader.loadTestsFromTestCase(FetchBudget)])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(('PASS' if result.wasSuccessful() else 'FAIL') + ' oracle-image')
    evidence = subprocess.run([sys.executable, '-I', str(ROOT / 'ci/evidence-test.py')])
    raise SystemExit(not result.wasSuccessful() or evidence.returncode != 0)
