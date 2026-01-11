from statistics import NormalDist
import numpy

delay = dict()
total_dp = 0
total_data = list()
sample_count = 100

#fd = open("chic-owamp.es.net_nettest.lbl.gov_packet-loss-rate_2021-11-01_2021-11-10.csv", 'r')
fd = open("nettest.lbl.gov_chic-owamp.es.net_packet-loss-rate_2021-11-01_2021-11-10.csv",'r')
for line in fd.readlines():

   line_s = line.strip().split(",")

   if ( len(line_s) == 8 ):

      time_stamp = line_s[6]
      loss = line_s[7]

      # 1200 comes from the 600 packets per test * 2 sinc we are 
      #   ignoring the negative side of the normal curve
      if ( not loss.isalpha() ):
         total_data.append( float(loss))
         # to get the approximate /packet/ distribution do this
         #total_data.append( float(loss)* 1200.0)

d_sum = numpy.sum(total_data)
d_sd = numpy.std(total_data)
d_mean = numpy.mean(total_data)

out_data = NormalDist(mu=d_mean,sigma=d_sd).samples(sample_count)
o_sd = numpy.std(out_data)
o_mean = numpy.mean(out_data)

for x in out_data:
   nx = abs(int(x))
   print("%02.11f" % abs(x))

   if ( nx in delay):
      delay[nx] = delay[nx] + 1
   else:
      delay[nx] = 1

#print("          %.10s | %.10s" % ("Sample","Generated"))
#print("    SD: %02.6f | %02.6f" % ( d_sd, o_sd,))
#print("  MEAN: %02.6f | %02.6f" % ( d_mean, o_mean,))
#print()
#print("   ",delay)

