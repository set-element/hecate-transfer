import json
import numpy
import pandas as pd
from statistics import NormalDist

sample_count = 100
total_data = list()
jitter_list = list()

fd = open("nettest.lbl.gov_chic-owamp.es.net_histogram-owdelay_2021-11-01_2021-11-10.data",'r')
   
for line in fd.readlines():

   res = json.loads(line.strip())
   element_count = 0
   element_product = 0.0

   for key in res.keys():
      #print(key," => ",res[key])
      element_count = element_count  + int(res[key])
      element_product = element_product + (int(res[key]) * float(key))

   if ( element_count > 0 ):
      total_data.append(element_product/element_count)
   else:
      total_data.append(0.0)
   
# now process the delay averages by looking at the diffs
data_points = len(total_data)
x = 0

while ( x < data_points - 1):
   #print( total_data[x]- total_data[x+1])
   jitter = ( total_data[x]- total_data[x+1])
   jitter_list.append( abs(jitter))
   x = x + 1

jitter_sd = numpy.std(jitter_list)
jitter_mean = numpy.mean(jitter_list)

out_data = NormalDist(mu=jitter_mean,sigma=jitter_sd).samples(sample_count)

for y in out_data:
   print ( abs(y))


