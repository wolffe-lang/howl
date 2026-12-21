#!/usr/bin/env python3
"""The plan job chooses the tier and prints one line saying what it chose it
from: the event, the event's action, the label the event added, the pull
request's labels, then the tier. The run API keeps none of a pull request
event's action or labels, so a reader of a finished run finds them only in
this line. An empty field prints as '-'.

`full-matrix` or `release-matrix` on a pull request, and every other event,
run the full Linux and macOS tier. Any other pull request runs the Linux PR
tier; the `ci` label asks for that tier, which every pull request here runs
already.

The rows run the plan step's own script, read from the workflow, with the
variables the step sets."""
import os
import pathlib
import re
import subprocess
import tempfile
import unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github' / 'workflows' / 'ci.yml'
LINE = re.compile(r'^tiers: event=\S+ action=\S+ label=\S+ labels=\S+ tier=(pr|full) linux=yes macos=(yes|no)$')


def plan_step():
    """The plan step's env and its run script, as the workflow writes them."""
    lines = WORKFLOW.read_text().splitlines()
    job = lines.index('  plan:')
    start = lines.index('      - id: plan', job)
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith('      - ') or (lines[i].strip() and not lines[i].startswith('        '))), len(lines))
    env, script, i = {}, [], start + 1
    while i < end:
        if lines[i] == '        env:':
            i += 1
            while i < end and lines[i].startswith('          '):
                key, value = lines[i].strip().split(':', 1)
                env[key] = value.strip()
                i += 1
        elif lines[i] == '        run: |':
            i += 1
            while i < end and (lines[i].startswith('          ') or not lines[i].strip()):
                script.append(lines[i][10:])
                i += 1
        else:
            i += 1
    return env, '\n'.join(script) + '\n'


def plan(event, action='', label='', labels=''):
    _, script = plan_step()
    with tempfile.TemporaryDirectory(prefix='howl-plan.') as temp:
        output = pathlib.Path(temp) / 'output'
        output.write_text('')
        step = pathlib.Path(temp) / 'plan.sh'
        step.write_text(script)
        # A field GitHub has no value for reaches the step as an empty string.
        env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'GITHUB_OUTPUT': str(output),
               'EVENT': event, 'ACTION': action, 'LABEL': label, 'LABELS': labels}
        p = subprocess.run(['bash', '-e', str(step)], env=env, capture_output=True, text=True, timeout=30)
        return p.returncode, p.stdout, p.stderr, output.read_text()


class Plan(unittest.TestCase):
    def check(self, line, tier, **event):
        self.assertRegex(line, LINE)
        code, out, err, output = plan(**event)
        self.assertEqual(code, 0, err)
        self.assertEqual([l for l in out.splitlines() if l.startswith('tiers: ')], [line])
        self.assertEqual(output, 'tier=%s\n' % tier)

    def test_an_opened_pull_request_with_no_label(self):
        self.check('tiers: event=pull_request action=opened label=- labels=- tier=pr linux=yes macos=no', 'pr',
                   event='pull_request', action='opened')

    def test_a_push_to_a_labelled_pull_request_keeps_its_labels(self):
        self.check('tiers: event=pull_request action=synchronize label=- labels=full-matrix tier=full linux=yes macos=yes',
                   'full', event='pull_request', action='synchronize', labels='full-matrix')

    def test_the_full_matrix_label_among_others(self):
        self.check('tiers: event=pull_request action=labeled label=full-matrix labels=bug,full-matrix tier=full linux=yes macos=yes',
                   'full', event='pull_request', action='labeled', label='full-matrix', labels='bug,full-matrix')

    def test_the_release_matrix_label(self):
        self.check('tiers: event=pull_request action=labeled label=release-matrix labels=release-matrix tier=full linux=yes macos=yes',
                   'full', event='pull_request', action='labeled', label='release-matrix', labels='release-matrix')

    def test_the_ci_label_asks_for_the_linux_tier(self):
        self.check('tiers: event=pull_request action=labeled label=ci labels=ci tier=pr linux=yes macos=no', 'pr',
                   event='pull_request', action='labeled', label='ci', labels='ci')
        self.check('tiers: event=pull_request action=reopened label=- labels=ci tier=pr linux=yes macos=no', 'pr',
                   event='pull_request', action='reopened', labels='ci')

    def test_another_label_asks_for_nothing(self):
        self.check('tiers: event=pull_request action=labeled label=bug labels=bug tier=pr linux=yes macos=no', 'pr',
                   event='pull_request', action='labeled', label='bug', labels='bug')
        self.check('tiers: event=pull_request action=synchronize label=- labels=full-matrix-old tier=pr linux=yes macos=no',
                   'pr', event='pull_request', action='synchronize', labels='full-matrix-old')

    def test_every_other_event_is_full(self):
        for event in ('push', 'schedule', 'workflow_dispatch'):
            with self.subTest(event=event):
                self.check('tiers: event=%s action=- label=- labels=- tier=full linux=yes macos=yes' % event, 'full',
                           event=event)

    def test_the_step_takes_its_fields_from_the_event(self):
        env, _ = plan_step()
        self.assertEqual(env, {
            'EVENT': '${{ github.event_name }}',
            'ACTION': '${{ github.event.action }}',
            'LABEL': '${{ github.event.label.name }}',
            'LABELS': "${{ join(github.event.pull_request.labels.*.name, ',') }}",
        })

    def test_the_gate_runs_these_rows(self):
        self.assertIn("'ci/plan-test.py'", (ROOT / 'tools' / 'gate').read_text())


class Verdict(unittest.TestCase):
    def test_requires_the_planned_jobs(self):
        tail = WORKFLOW.read_text().split('  tier:\n', 1)[1]
        script = '\n'.join(line[10:] for line in tail.split('        run: |\n', 1)[1].splitlines())
        for tier, plan_result, linux, macos, ok in (
                ('pr', 'success', 'success', 'skipped', True),
                ('full', 'success', 'success', 'success', True),
                ('full', 'success', 'success', 'skipped', False),
                ('full', 'success', 'success', 'failure', False),
                ('full', 'success', 'skipped', 'success', False),
                ('pr', 'failure', 'success', 'skipped', False),
                ('', 'success', 'success', 'skipped', False)):
            with self.subTest(tier=tier, plan=plan_result, linux=linux, macos=macos):
                result = subprocess.run(['bash', '-c', script], timeout=10, capture_output=True,
                                        env={'PATH': '/usr/bin:/bin', 'TIER': tier, 'PLAN_RESULT': plan_result,
                                             'LINUX_RESULT': linux, 'MACOS_RESULT': macos})
                self.assertEqual(result.returncode == 0, ok, result.stderr)


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__)))
    print(('PASS' if result.wasSuccessful() else 'FAIL') + ' plan-line')
    raise SystemExit(not result.wasSuccessful())
