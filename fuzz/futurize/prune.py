import os, sys
import codecs
from lib2to3.pgen2 import tokenize
removed = 0
for root, _, files in os.walk(sys.argv[1]):
    for f in files:
        if f.endswith('.py'):
            p = os.path.join(root, f)
            try:
                codecs.lookup(tokenize.detect_encoding(open(p, 'rb').readline)[0])
                compile(open(p).read(), f, 'exec', 0, 1)
            except (SyntaxError, TypeError, LookupError): os.remove(p); removed += 1
print removed
