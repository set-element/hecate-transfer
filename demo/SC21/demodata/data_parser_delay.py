import json
import numpy
from statistics import NormalDist

# how many data points
sample_count = 100
delay = dict()
total_dp = 0
total_data = list()

fd = open("nettest.lbl.gov_chic-owamp.es.net_histogram-owdelay_2021-11-01_2021-11-10.data",'r')
#fd = open("nettest.lbl.gov_chic-owamp.es.net_histogram-owdelay_2021-10-24_2021-10-25.data",'r')
for line in fd.readlines():

   res = json.loads(line.strip())
   #print(" - - - - - - - - - - - - -")
   for key in res.keys():
      #print(key," => ",res[key])

      if ( key in delay ):
         delay[key].append( res[key] )
      else:
         delay[key] = list()
         delay[key].append(res[key])

      total_dp = total_dp + res[key]
      #total_data.append(res[key])


# how many data points do we have anyway?
for i in delay :
   s = sum(delay[i])
   r = s/total_dp
   p = float(i)*r
   total_data.append(p)
   #print(i,r,p)

delay_sum = numpy.sum(total_data)
delay_mean = numpy.mean(total_data)
delay_sd = numpy.std(total_data)

out_data = NormalDist(mu=delay_mean,sigma=delay_sd).samples(sample_count)

for y in out_data:
   print ( abs(y))

