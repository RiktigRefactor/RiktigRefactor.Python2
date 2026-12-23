import os, sys, types, subprocess, collections
P = os.environ.get('PY27', 'python2.7')
def shape(c):
    return (c.co_code, tuple(shape(k) if isinstance(k, types.CodeType) else (type(k).__name__, repr(k)) for k in c.co_consts),
            c.co_names, c.co_varnames, c.co_freevars, c.co_cellvars, c.co_argcount)
def run(path):
    p = subprocess.Popen([P, '-B', os.path.basename(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=os.path.dirname(path))
    o, e = p.communicate()
    return o, p.returncode, (e.strip().split('\n') or [''])[-1]
orig, new = sys.argv[1:]
count = collections.Counter(); examples = {}
for name in sorted(os.listdir(orig)):
    a = open(os.path.join(orig, name)).read(); b = open(os.path.join(new, name)).read()
    kind = name.rsplit('_', 1)[0]
    try: ca = compile(a, name, 'exec', 0, 1)
    except SyntaxError: count['generated_invalid'] += 1; continue
    try: cb = compile(b, name, 'exec', 0, 1)
    except SyntaxError: verdict = 'INVALID_OUTPUT'
    else:
        if shape(ca) == shape(cb): verdict = 'same_bytecode'
        else:
            verdict = 'behavior_same' if run(os.path.join(orig, name)) == run(os.path.join(new, name)) else 'BEHAVIOR_CHANGED'
    count[(kind, verdict)] += 1
    if verdict.isupper(): examples.setdefault((kind, verdict), []).append(name)
for k, v in sorted(count.items()): print k, v
print
for k, v in sorted(examples.items()):
    names = sorted(v, key=lambda n: len(open(os.path.join(orig, n)).read()))
    seen = set()
    for n in names:
        last = open(os.path.join(new, n)).read().split('class o: pass\n')[-1]
        first = open(os.path.join(orig, n)).read().split('class o: pass\n')[-1]
        key = ''.join(ch for ch in first.split('\n')[0] if ch.isalpha() or ch in ' ._')[:14]
        if key in seen: continue
        seen.add(key)
        print '=====', k, n; print first.strip(); print '  -->'; print last.strip()
        print '  before', run(os.path.join(orig, n)); print '  after ', run(os.path.join(new, n))
        if len(seen) >= 7: break
