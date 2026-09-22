"""Local scoring invariants: deterministic routes and no valid score on transport failure."""
from urllib.parse import urlsplit, urlunsplit
import socket

def browser_url(product, value):
    url=urlsplit(value)
    if url.scheme!='http' or url.netloc!='172.17.0.1:18280' or url.path!='/_web' or url.fragment:
        raise ValueError('Unexpected official scoring URL')
    return urlunsplit(url._replace(netloc='localhost:18280')) if product=='gologin' else value

def require_free_ports():
    for host,port in [('127.0.0.1',18280),('172.17.0.1',18280),('127.0.0.1',18281)]:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            try: sock.bind((host,port))
            except OSError as error: raise RuntimeError(f'Scoring port occupied: {host}:{port}') from error

def score_validity(report, jobs):
    if report.get('infrastructureError') or report.get('error') or report.get('scoreError'):
        return False
    if not jobs or any(j.get('status')!='passed' for j in jobs.values()):
        return False
    results=report.get('results',{})
    # A genuine detector gate failure may stop the official schedule early.
    gate_failure=any(isinstance(r,dict) and (r.get('headless_failed') or
        (r.get('expected_framework')=='human' and (r.get('headless') or r.get('submitted_framework')))) for r in results.values())
    full=len(jobs)==10 and all(str(i) in results for i in range(13))
    observed=sum(isinstance(r,dict) and r.get('expected_framework')!='human' for r in results.values())
    early_gate=gate_failure and report.get('scoreResponse')==0 and observed==len(jobs)
    return 'scoreResponse' in report and (full or early_gate)
