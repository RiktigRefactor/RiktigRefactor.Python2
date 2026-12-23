import random, os, sys
R = random.Random(int(sys.argv[2])); out = sys.argv[1]
def expr(d=0):
    atoms = ['1','0','2','"a"','""','None','x','y','-1','(1, 2)','()','[3]','t','1L','0777','2.5']
    if d > 2 or R.random() < .4: return R.choice(atoms)
    f = R.choice(['%s or %s','%s and %s','not %s','%s if %s else %s','(%s)','%s == %s','(%s, %s)','[%s, %s]',
                  '-(%s)','str(%s)','(lambda: %s)()','%s <> %s','`%s`','(%s,)','%s in (%s, %s)','%s < %s < %s'])
    return f % tuple(expr(d+1) for _ in range(f.count('%s')))
HEAD = 'x = 1\ny = "a"\nt = (1,)\nd = {1: 2, "a": 3, (1,): 4}\n'
def stmt():
    e = expr
    return R.choice({
 'has_key':['print d.has_key(%s)'%e(), 'print not d.has_key(%s)'%e(), 'print d.has_key(%s) == %s'%(e(),e()),
            'print d.has_key(%s) in (True, False)'%e(), 'print -d.has_key(%s)'%e(), 'print d.has_key(%s) ** 2'%e()],
 'print':['print %s'%e(), 'print %s, %s'%(e(),e()), 'print %s,\nprint %s'%(e(),e()), 'print (%s), %s'%(e(),e()),
          'print (%s)'%e(), 'print', 'print >>sys.stdout, %s'%e(), 'print >>None, %s,'%e(), 'print "a\\n",\nprint %s'%e(),
          'print(%s, %s)'%(e(),e()), 'print()', 'print(%s) if x else 0'%e(), 'print (%s) or %s'%(e(),e())],
 'raise':['raise ValueError, %s'%e(), 'raise ValueError(%s), None'%e(), 'raise (ValueError, TypeError), %s'%e(),
          'raise KeyError, (%s, %s)'%(e(),e()), 'raise ValueError, %s, None'%e(), 'raise E, ValueError(%s)'%e()],
 'except':['try:\n    raise KeyError(%s)\nexcept KeyError, (a,):\n    print a'%e(),
           'try:\n    raise IOError(1, %s)\nexcept IOError, (n, s):\n    print n, s'%e(),
           'try:\n    int("z")\nexcept (ValueError, TypeError), o.z:\n    print type(o.z)',
           'try:\n    int("z")\nexcept ValueError, q:\n    print q'],
 'exec':['exec "print %r" % x', 'exec "z = x" in {"x": %s}\nprint "ok"'%e(),
         'def f():\n    exec "z = 5"\n    return z\nprint f()', 'exec("print x") in {"x": 7}'],
 'long':['print repr(%sL)'%R.randint(0,9), 'print type(%sL).__name__'%R.randint(0,9), 'print repr(0%s)'%R.randint(0,7),
         'print repr(2147483647 + 1L - 1)'],
 'idioms':['print type(x) == type(%s)'%e(), 'class S(int): pass\nprint type(S(1)) == int', 'class S(str): pass\nprint type(S()) != str',
           'def f():\n    v = list((3, 1))\n    v.sort()\n    return v\nprint f()', 'def f(v):\n    v = list(v)\n    v.sort()\n    return v\nprint f((2,1))',
           'i = 0\nwhile 1:\n    i += 1\n    break\nprint i', 'from types import IntType\nprint type(x) is IntType'],
 'calls':['print reduce(lambda a, b: a + b, [1, 2], %s)'%R.randint(0,3), 'print apply(max, (%s, %s))'%(e(),e()),
          'def g(*a, **k): return a, k\nprint apply(g, t, {"k": %s})'%e(), 'print intern("ab")',
          'def reduce(a, b): return "mine"\nprint reduce(1, 2)', 'def apply(a): return "mine", a\nprint apply(%s)'%e(),
          'def intern(a): return "mine"\nprint intern("q")'],
 'names':['print sys.maxint > 0', 'def f(): pass\nprint f.func_name', 'class C: \n    func_name = "n"\nprint C().func_name',
          'class C:\n    im_func = 3\nprint C.im_func', 'print issubclass(KeyError, StandardError)', 'print isinstance(GeneratorExit(), StandardError)',
          'import types\nprint types.StringType("s")', 'import types\nprint isinstance(u"a", types.StringTypes)',
          'def f(a, (b, c)=(2, 3)): return a, b, c\nprint f(%s)'%e(), 'f = lambda (a, b): a + b\nprint f((1, 2))',
          'def f((a, b)):\n    """doc"""\n    return a\nprint f.__doc__, f((%s, 2))'%e(),
          'print isinstance(x, (int, int))', 'print [v for v in 1, 2], {%s: 1 for q in [0]}.keys()'%R.choice(['1','x']),
          'try:\n    int("z")\nexcept:\n    print sys.exc_type, sys.exc_value', 'def g():\n    try:\n        yield 1\n    except ValueError, q:\n        print q\nh = g()\nnext_value = h.next()\nh.throw(ValueError, %s)'%e()],
 'next':['it = iter([1, 2])\nprint it.next()', 'class C:\n    def next(self): return "m"\nprint C().next()',
         'class C:\n    def __init__(self): self.next = lambda: 5\nprint C().next()', 'def next(a): return "mine"\nit = iter([1])\nprint it.next()',
         'next = 5\nit = iter([next])\nprint it.next()'],
 'import':['import string\nprint string.digits', 'import os.path as p\nprint p.sep'],
    }[kind])
kinds = ['has_key','print','raise','except','exec','long','idioms','calls','names','next','import']
for i in range(int(sys.argv[3])):
    kind = kinds[i % len(kinds)]
    body = 'import sys\n' + HEAD + 'class E(Exception): pass\nclass o: pass\n' + stmt() + '\n'
    open(os.path.join(out, '%s_%05d.py' % (kind, i)), 'w').write(body)
