#!/Users/scampbell/opt/anaconda3/bin/python

import sys
# take a 00.000011 and return a /10

for line in sys.stdin:
    #l = line.split()
    n = float(line)

    print("%f"% round(n,2))
