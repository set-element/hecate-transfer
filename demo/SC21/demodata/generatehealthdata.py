import random
import csv


filepath="4nodehealth.csv"
rowsnumber =100

def generatefile():
    f=open(filepath,'w')

    header=['Time', '1to2-delay','1to2-jitter', '1to2-loss', 
    '2to4-delay','2to4-jitter', '2to4-loss',
    '1to3-delay','1to3-jitter', '1to3-loss', 
    '3to4-delay','3to4-jitter', '3to4-loss', ]

    writer =csv.writer(f)

    writer.writerow(header)

    for i in range(rowsnumber):
        writer.writerow((i,random.uniform(0,1),random.uniform(0,1),random.uniform(0,1),
        random.uniform(0,1),random.uniform(0,1),random.uniform(0,1),
        random.uniform(0,1),random.uniform(0,1),random.uniform(0,1),
        random.uniform(0,1),random.uniform(0,1),random.uniform(0,1)))

    #print(random.uniform(0,1))
    f.close()


generatefile()