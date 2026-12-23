import os, sys, types, collections
def shape(c):
    return (c.co_code, tuple(shape(k) if isinstance(k, types.CodeType) else (type(k).__name__, repr(k)) for k in c.co_consts), c.co_names, c.co_varnames, c.co_argcount)
d = sys.argv[1]; c = collections.Counter(); bad = []
for root, _, files in os.walk(d):
    for f in files:
        if not f.endswith('.py'): continue
        n = os.path.join(root, f); o = 'orig' + n[len(d):]
        a, b = open(o).read(), open(n).read()
        ca = compile(a, f, 'exec', 0, 1)
        c['files'] += 1
        if a == b: continue
        c['changed'] += 1
        try: cb = compile(b, f, 'exec', 0, 1)
        except (SyntaxError, TypeError), e: c['invalid_output'] += 1; bad.append((n, str(e))); continue
        c['changed_same_bytecode' if shape(ca) == shape(cb) else 'changed_bytecode_differs'] += 1
        for label, mark in [('adds_future_import','from future'), ('adds_raise_','raise_('), ('adds_with_traceback','.with_traceback('), ('adds_sys_intern','sys.intern(')]:
            if mark in b and mark not in a: c[label] += 1
for k, v in sorted(c.items()): print k, v
for x in bad: print x
