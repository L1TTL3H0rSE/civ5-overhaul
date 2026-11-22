"""A single supervised tooltip delivery, with immutable phase evidence and one report."""
import argparse
import json
import os
from pathlib import Path
import time
import sys

import tooltip_job
import tooltip_results
from tooltip_route import (PHASES, DEADLINES, command, configure_prep, digest, generate,
                           identity, load, match, require, sha, storage, validate_manifest,
                           verify_inputs, write_new)


def atomic_report(path, value):
    temporary = path.with_suffix('.tmp')
    with temporary.open('w', encoding='utf8', newline='\n') as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write('\n')
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def review_clears(review, manifest, phase, result, result_sha):
    """A review can classify a concrete delta, never waive a failed/missing gate."""
    if result['status'] != 'REVIEW_REQUIRED' or not review:
        return False
    require(review.get('candidate_id') == manifest['candidate_id'] and review.get('run') == manifest['run'],
            'Review names another candidate/run')
    entries = review.get('phases', {})
    if phase not in entries:
        return False
    entry = entries[phase]
    require(entry.get('result_sha256') == result_sha and entry.get('differences') == result['differences'],
            'Review does not bind the exact phase result/deltas')
    require(entry.get('decision') == 'ACCEPT' and isinstance(entry.get('reason'), str) and entry['reason'].strip(),
            'Independent review must explicitly classify each listed delta')
    require(review.get('reviewer') and review.get('worker') and review.get('reviewer') != review.get('worker'), 'Independent reviewer required')
    return True


class Delivery:
    """Fixed phase order. Tests inject harmless execution, not a public arbitrary-command API."""

    def __init__(self, manifest, executor, verifier=verify_inputs, classifier=tooltip_results.classify,
                 command_builder=command, configure=configure_prep, measure=storage):
        self.manifest, self.executor = manifest, executor
        self.verify, self.classify, self.command, self.configure, self.measure = verifier, classifier, command_builder, configure, measure
        self.run = Path(manifest['run'])
        self.report_path = self.run/'report.json'
        self.pause = self.run/'PAUSE'
        self.last_storage = 0
        self.storage_pass = False

    def storage_ok(self):
        if time.monotonic() - self.last_storage >= 2:
            self.measured = self.measure(self.manifest)
            self.storage_pass = self.measured['bytes'] + self.measured['forecast_reserve_gib']*1024**3 <= 100*1024**3
            self.last_storage = time.monotonic()
        return self.storage_pass

    def save(self, report):
        report['updated_unix'] = time.time()
        report['wall_seconds'] = report['updated_unix'] - report['started_unix']
        report['phase_seconds'] = sum(row.get('elapsed_s', 0) for row in report['phases'].values())
        report['unallocated_seconds'] = report['wall_seconds'] - report['phase_seconds']
        atomic_report(self.report_path, report)

    def run_phases(self, review=None):
        manifest = self.manifest
        report = load(self.report_path) if self.report_path.exists() else dict(
            candidate_id=manifest['candidate_id'], run=manifest['run'], started_unix=time.time(),
            status='ACTIVE', phases={}, decisions=[], root_interventions=None, retry_count=0,
            first_product_observation=None, measurement_note='External interventions and human observation are unknown unless recorded by the delivery owner.',
            unverified=['M3', 'ordinary manual SaveMenu and fresh reload', 'live3D tooltip/VP resource callbacks',
                        'C5z/save/camera/visibility/T140/LA1 full gameplay objective', 'post-resumption real workflow pilot'])
        require(report['candidate_id'] == manifest['candidate_id'], 'Report belongs to another candidate')
        (self.run/'results').mkdir(exist_ok=True)
        (self.run/'evidence').mkdir(exist_ok=True)
        chain = manifest['candidate_id']
        for phase in PHASES:
            if self.pause.exists():
                report.update(status='PAUSED', next_phase=phase)
                self.save(report)
                return report
            try:
                self.verify(manifest)
                # Downstream source/binary/profile/fixture changes invalidate only their dependent work.
                for prior in report['phases'].values():
                    for row in prior.get('immutable_outputs', []) + prior.get('artifacts', []):
                        match(row)
                path = self.run/'results'/(phase+'.json')
                if phase in report['phases']:
                    retained = report['phases'][phase]
                    require(sha(path) == retained['result_sha256'], 'Immutable phase result changed')
                    result = load(path)
                    require(result['input_chain'] == chain and result['candidate_id'] == manifest['candidate_id'],
                            'Phase dependency changed')
                else:
                    evidence = self.run/'evidence'/phase
                    require(not evidence.exists() and not path.exists(),
                            'Unknown/partial previous execution retained; observe owner, do not duplicate/retry')
                    imported = phase in manifest.get('imports', {})
                    if phase == 'prep' and not imported:
                        self.configure(manifest)
                    evidence.mkdir()
                    argv, cwd, env = self.command(manifest, phase)
                    env.update(TEMP=str(evidence), TMP=str(evidence))
                    report.update(status='RUNNING', next_phase=phase, owner=self.executor.owner())
                    self.save(report)
                    phase_started = time.time()
                    terminal = (tooltip_results.import_terminal(manifest, phase, evidence) if imported else
                                self.executor.run(argv, cwd, env, evidence, DEADLINES[phase], self.pause.exists, self.storage_ok, phase))
                    write_new(evidence/'terminal.json', terminal)
                    self.verify(manifest)
                    for prior in report['phases'].values():
                        for row in prior.get('immutable_outputs', []):
                            match(row)
                    try:
                        result = self.classify(manifest, phase, evidence, terminal)
                        if imported and phase == 'play3dcpu':
                            result.update(status='REVIEW_REQUIRED', differences=result['differences'] +
                                          ['retained CPU semantic acceptance outstanding'])
                    except (ValueError, KeyError, TypeError, OSError, AssertionError) as error:
                        result = dict(status='FAILED', error=str(error), differences=[], artifacts=[], immutable_outputs=[])
                    result.update(candidate_id=manifest['candidate_id'], input_chain=chain, phase=phase,
                                  command=argv, cwd=cwd, elapsed_s=terminal['elapsed_s'], started_unix=phase_started,
                                  finished_unix=time.time(), retained_elapsed_s=terminal.get('retained_elapsed_s'),
                                  terminal=identity(evidence/'terminal.json'))
                    result['artifacts'].extend(identity(p) for p in sorted(evidence.iterdir()) if p.is_file())
                    write_new(path, result)
                    report['phases'][phase] = dict(result, result_sha256=sha(path))
                    self.save(report)
                result_sha = sha(path)
                if result['status'] == 'REVIEW_REQUIRED':
                    try:
                        cleared = review_clears(review, manifest, phase, result, result_sha)
                    except ValueError as error:
                        report['review_error'] = str(error)
                        cleared = False
                    if not cleared:
                        report.update(status='REVIEW_REQUIRED', next_phase=phase)
                        self.save(report)
                        return report
                    record = dict(phase=phase, reviewer=review['reviewer'], result_sha256=result_sha,
                                  reason=review['phases'][phase]['reason'], review_sha256=digest(review))
                    if record not in report['decisions']:
                        report['decisions'].append(record)
                elif result['status'] != 'ACCEPTED':
                    report.update(status='FAILED', next_phase=phase)
                    self.save(report)
                    return report
                chain = digest({'previous': chain, 'result': result_sha})
            except (ValueError, OSError, KeyError, AssertionError) as error:
                report.update(status='BLOCKED', next_phase=phase, error=str(error))
                self.save(report)
                return report
        report.update(status='FIRST_SIX_MACHINE_COMPLETE', next_phase='independent final acceptance and broader gameplay route',
                      result_chain=chain, build_count=int('build' not in manifest.get('imports', {})),
                      retained_build_count=int('build' in manifest.get('imports', {})),
                      independent_review_rounds=len({row['review_sha256'] for row in report['decisions']}),
                      intermediate_decisions=len(report['decisions']))
        self.save(report)
        return report


def main():
    require(sys.flags.optimize == 0, 'Optimization would disable inherited guard assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    make = commands.add_parser('manifest')
    for name in ('source-inventory', 'source-review', 'run', 'name'):
        make.add_argument('--'+name, required=True)
    make.add_argument('--retained', action='store_true', help='Import qualified retained P/B/GP and stop for bound CPU review')
    make.add_argument('--bundle-dir', default='D:/civ5-bundles/cl30-r1', help='Existing immutable bundle for fresh preparation')
    make.add_argument('--bundle-tag', default='cl30-r1', help='Actual bundle tag; published cl30-r1 remains the default')
    make.add_argument('--bundle-manifest-sha256', help='Independently approved SHA256SUMS hash, required for a new bundle tag')
    make.add_argument('--powershell', help='PowerShell 7 executable; default: pwsh on PATH')
    for name in ('run', 'observe', 'pause'):
        sub = commands.add_parser(name)
        sub.add_argument('manifest', type=Path)
        if name == 'run':
            sub.add_argument('--execute-after-owner-resumption', action='store_true')
            sub.add_argument('--review', type=Path)
    args = parser.parse_args()
    if args.action == 'manifest':
        print(generate(args.source_inventory, args.source_review, args.run, args.name, args.retained,
                       args.bundle_dir, args.powershell, args.bundle_tag, args.bundle_manifest_sha256))
        return
    manifest = load(args.manifest)
    run = Path(manifest['run'])
    require(run == args.manifest.absolute().parent, 'Manifest/report path mismatch')
    if args.action == 'pause':
        (run/'PAUSE').touch(exist_ok=True)
        print('Pause requested; no subsequent phase may start.')
        return
    report_path = run/'report.json'
    report = load(report_path) if report_path.exists() else None
    if args.action == 'observe':
        print(json.dumps({'report': report, 'owner_state': tooltip_job.observe(report['owner']) if report and report.get('owner') else 'NOT_STARTED'}))
        return
    require(args.execute_after_owner_resumption, 'Freeze: execution requires explicit owner resumption; fake tests do not lift it')
    validate_manifest(manifest)
    if report and report.get('owner'):
        state = tooltip_job.observe(report['owner'])
        require(state == 'OWNER_GONE_NO_CHILDREN', 'Recover observation of existing workload: ' + state)
        require(report['status'] not in ('RUNNING', 'FAILED', 'BLOCKED'),
                'Retained failed/unknown run cannot be restarted; diagnose and use a new candidate/run')
    job = tooltip_job.WindowsJob(manifest['candidate_id'])
    review = load(args.review) if args.review else None
    result = Delivery(manifest, job).run_phases(review)
    print(json.dumps({'status': result['status'], 'report': str(report_path), 'next': result['next_phase']}))


if __name__ == '__main__':
    main()
