"""The converter's tools kept loaded: a few Python processes that stay up for a build and run its tools one after
another, in place of a new Python process for every run.

A build runs about 170 tools (fh6_model.py for each model, swatchbin.py for each map, and so on), and each new
process spent about 0.6 s starting Python and importing numpy and the tool before doing any work: on the M5 CS '22
that was 35 s of the runs made one after another, and more of the ones made at once.

    Tools(n).run([script, arg, ...])    one run: an object with stdout, stderr and returncode, as subprocess.run()
                                        gives them with capture_output=True, text=True, encoding='utf-8',
                                        errors='replace'; None when no tool process can take it (the caller starts a
                                        process of its own then, as before)
    Tools(n).close()                    ends the processes
    python tool_runs.py serve           a tool process (started by Tools)

A run in a tool process is made to match a run in a process of its own:
- the tool's file is compiled once, and run each time with new globals of its own as __main__, so nothing the tool
  keeps in its globals lasts from one run to the next. What it imports stays imported (that is the saving): numpy,
  and the converter's own modules, which keep nothing that depends on a run;
- sys.argv, sys.path and os.environ are put back after each run;
- what it prints is caught as the bytes a process of its own would have written to its pipes (the same encoding,
  the same line ends) and decoded by the caller as subprocess does, so a log reads the same either way;
- sys.exit() and an error that isn't caught end the run, not the process, with the exit code and the text a process
  of its own would have given.
FH6_TOOLS_LOADED=0 in the environment turns this off (every run a process of its own, as before)."""
import base64
import gc
import io
import json
import os
import queue
import subprocess
import sys
import threading
import traceback
import types


# ------------------------------------------------------------------------------------------------- the caller's side

def enabled():
    return os.environ.get('FH6_TOOLS_LOADED', '1').strip().lower() not in ('0', 'no', 'off', 'false')


def _text(b64):
    """A run's output as subprocess.run(text=True, encoding='utf-8', errors='replace') reads a pipe."""
    return io.TextIOWrapper(io.BytesIO(base64.b64decode(b64)), encoding='utf-8', errors='replace').read()


class _Server:
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, os.path.abspath(__file__), 'serve'], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE)

    def ask(self, argv):
        self.p.stdin.write((json.dumps({'argv': list(argv)}) + '\n').encode('utf-8'))
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise OSError('the tool process ended')
        r = json.loads(line)
        return types.SimpleNamespace(stdout=_text(r['out']), stderr=_text(r['err']), returncode=r['code'], args=argv)

    def end(self):
        try:
            self.p.stdin.close()
        except OSError:
            pass
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            self.p.kill()
        try:
            self.p.stdout.close()
        except OSError:
            pass


class Tools:
    """Up to n tool processes, each started when a run first finds none free."""

    def __init__(self, n=None):
        self.n = max(1, n or os.cpu_count() or 4)
        self.free = queue.LifoQueue()
        self.lock = threading.Lock()
        self.started, self.closed = [], False

    def _take(self):
        try:
            return self.free.get_nowait()
        except queue.Empty:
            pass
        with self.lock:
            if self.closed:
                return None
            if len(self.started) < self.n:
                try:
                    s = _Server()
                except OSError:
                    return None
                self.started.append(s)
                return s
        return self.free.get()

    def run(self, argv):
        s = self._take()
        if s is None:
            return None
        try:
            r = s.ask(argv)
        except (OSError, ValueError, KeyError):
            # the process ended or answered with something else: it's dropped (another is started in its place when
            # one is wanted), and the caller makes this run in a process of its own
            with self.lock:
                if s in self.started:
                    self.started.remove(s)
            s.end()
            return None
        self.free.put(s)
        return r

    def close(self):
        with self.lock:
            self.closed = True
            started, self.started = self.started, []
        for s in started:
            s.end()


# ---------------------------------------------------------------------------------------------- a tool process's side

def _serve():
    # the pipe the answers go down is kept apart: whatever writes to the process's own output during a run (nothing
    # of the tools' does) can't get in between them
    out = os.fdopen(os.dup(sys.stdout.fileno()), 'wb')
    enc = (sys.stdout.encoding, sys.stdout.errors), (sys.stderr.encoding, sys.stderr.errors)
    null = os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, sys.stdout.fileno())
    os.close(null)
    real = sys.stdout, sys.stderr
    code_of = {}
    for line in sys.stdin.buffer:
        argv = json.loads(line)['argv']
        script = os.path.abspath(argv[0])
        raw = io.BytesIO(), io.BytesIO()
        caught = [io.TextIOWrapper(b, encoding=e, errors=x, write_through=True) for b, (e, x) in zip(raw, enc)]
        sys.stdout, sys.stderr = caught
        kept = sys.argv, list(sys.path), dict(os.environ), sys.stdin
        sys.stdin = io.StringIO()  # the process's own carries the runs asked for
        code = 0
        try:
            if script not in code_of:
                with open(script, 'rb') as f:
                    code_of[script] = compile(f.read(), script, 'exec')
            sys.argv = [script] + list(argv[1:])
            sys.path.insert(0, os.path.dirname(script))
            main = types.ModuleType('__main__')
            main.__file__ = script
            exec(code_of[script], main.__dict__)
        except SystemExit as e:
            if e.code is None:
                code = 0
            elif isinstance(e.code, int):
                code = e.code
            else:
                print(e.code, file=sys.stderr)
                code = 1
        except BaseException as e:  # noqa: as Python ends a script on an error that isn't caught
            tb = e.__traceback__  # its first frame is this function's: Python's own report starts at the tool's
            traceback.print_exception(type(e), e, tb.tb_next if tb is not None else None)
            code = 1
        finally:
            for s in (sys.stdout, sys.stderr):
                try:
                    s.flush()
                except (OSError, ValueError):
                    pass
            sys.stdout, sys.stderr = real
            sys.argv, sys.stdin = kept[0], kept[3]
            sys.path[:] = kept[1]
            if dict(os.environ) != kept[2]:
                os.environ.clear()
                os.environ.update(kept[2])
            main = None
            gc.collect()  # the run's globals (and the files they held open) go now, as when a process ends
        out.write((json.dumps({'code': code, 'out': base64.b64encode(raw[0].getvalue()).decode('ascii'),
                               'err': base64.b64encode(raw[1].getvalue()).decode('ascii')}) + '\n').encode('ascii'))
        out.flush()
        caught = None


if __name__ == '__main__':
    if sys.argv[1:] == ['serve']:
        _serve()
    else:
        sys.exit(__doc__)
