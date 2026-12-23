import os, subprocess
P = os.environ.get('PY27', 'python2.7')
def run(d, n):
    p = subprocess.Popen([P, '-B', n], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    o, e = p.communicate(); return o, p.returncode, (e.strip().split('\n') or [''])[-1]
for n in sorted(os.listdir('h_orig')):
    if n == 'string.py': continue
    a, b = run('h_orig', n), run('h_new', n)
    if a != b: print '=====', n; print open('h_new/' + n).read().strip(); print ' before', a; print ' after ', b
    else: print 'same', n
