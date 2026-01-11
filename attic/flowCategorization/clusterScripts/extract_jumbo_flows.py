import re
import numpy as np

print('"src_sysnum","dest_sysnum",index,"client_ip","client_port","server_ip","server_port","cs_data_ratio","cs_data_ratio_norm","cs_psize_ratio","cs_psize_ratio_norm","client_velocity","client_avg_size","server_velocity","server_avg_size","total_packets","total_bytes","total_client_packets","total_client_bytes","total_server_packets","total_server_bytes"')

# Extract records tht match our notion of "jumbo flows"
#fd = open("rawData/global-run3-15min.csv",'r')
#fd = open("rawData/global-clean2-15min.csv")
fd = open("rawData/global-clean3-60min.csv")

for line in fd.readlines():
    line_s = line.split(",")

    try:
        float(line_s[1].strip("\""))
    except:
        continue

    # 1  "src_sysnum","dest_sysnum",index,"client_ip","client_port","server_ip","server_port","cs_data_ratio","cs_data_ratio_norm",
    # 10 "cs_psize_ratio","cs_psize_ratio_norm","client_velocity","client_avg_size","server_velocity","server_avg_size","total_packets",
    # 17 "total_bytes","total_client_packets","total_client_bytes","total_server_packets","total_server_bytes"
    #
    server_port = int(line_s[6].strip("\""))
    cs_data_ratio_norm = float(line_s[8].strip("\""))
    cs_psize_ratio = float(line_s[9].strip("\""))
    cs_psize_ratio_norm = float(line_s[10].strip("\""))
    client_velocity = float(line_s[11].strip("\""))
    client_avg_size = float(line_s[12].strip("\""))
    server_velocity = float(line_s[13].strip("\""))
    server_avg_size = float(line_s[14].strip("\""))
    total_packets = float(line_s[15].strip("\""))
    total_bytes = float(line_s[16].strip("\""))
    #print( server_port )

    # Use this to identify elephant flows
    #if ( cs_psize_ratio_norm > 200 and cs_data_ratio_norm > 500 and (client_velocity > 1 or server_velocity > 1) ):
    if ( cs_psize_ratio_norm > 200 and cs_data_ratio_norm > 300 ):
    #    #print(">>>>> RATIO:",cs_psize_ratio_norm, " DATA_RATIO:", cs_data_ratio_norm, " CVEL:", client_velocity, " SVEL:", server_velocity, " TOTBYTES:", total_bytes) 
    #    print(line) 


    # Use this to identify interactive flows
    #if ( cs_psize_ratio_norm < 1.5 and (client_avg_size < 800 and server_avg_size < 800) and total_packets > 50):
    # specific ssh "interactive"
    #if ( cs_psize_ratio_norm < 1.5 and (client_avg_size < 800 and server_avg_size < 800) and total_packets > 5 and server_port==22):
        #print(">>>>> RATIO:",cs_psize_ratio_norm, " DATA_RATIO:", cs_data_ratio_norm, " CAVSIZE:", client_avg_size, " SAVSIZE:", server_avg_size, " TOTBYTES:", total_bytes, " TOTPKTS:", total_packets) 
        print(line) 


    #if ( server_port == 80 ):
    #if ( server_port == 443 ):
    #    print(line)
    

