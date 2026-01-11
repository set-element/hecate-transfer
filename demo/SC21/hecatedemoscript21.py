#!/usr/bin/env python
import sys
sys.path.append('../../')
from ML_model import testnn

import json
import csv
import yaml
import networkx as nx
import matplotlib.pyplot as plt
import time
import pandas as pd
import numpy as np

import math
import random


network_yaml="demodata/sc21.yaml"
traffic_sample="demodata/traffic_sample.csv"

def generate_traffic_profile():
    total_FLOWS=100

    for f in range(total_FLOWS):
        EorM= random.randint(0,9)
        src=random.randint(1,3)
        dest=random.randint(4,5)
        #if between 2 assign best effort 4-9 mouse else elephant
        if(EorM<=1):
            flowname="BE"
            if src==1:
                flowsrc='A'
            elif src==2:
                flowsrc='B'
            else:
                flowsrc='C'
                
            if dest==4:
                flowdest='D'
            else:
                flowdest='E'
            flowsize=random.randint(1,2)
            flowdur=random.randint(1,3)
        elif(EorM<=4):
            flowname="TC1"
            if src==1:
                flowsrc='A'
            elif src==2:
                flowsrc='B'
            else:
                flowsrc='C'
                
            if dest==4:
                flowdest='D'
            else:
                flowdest='E'
            flowsize=random.randint(3,5)
            flowdur=random.randint(2,4)
        else:
            flowname="TC2"
            if src==1:
                flowsrc='A'
            elif src==2:
                flowsrc='B'
            else:
                flowsrc='C'
                
            if dest==4:
                flowdest='D'
            else:
                flowdest='E'
            flowsize=random.randint(5,7)
            flowdur=random.randint(5,8)
				
        print(str(flowname)+','+str(flowsrc)+','+str(flowdest)+','+str(flowsize)+','+str(flowdur))


def main():
    #starting demo to mimic G2
    print("################################################")
    print("Welcome to our HECATE 2021 Demo!!!!!")
    print("################################################")
    print("....")    #time.sleep(2)
    print("...")
    print("..")
    print(".")
    print("Loading our demonstration topology")

    
    #show topology and active animation
    
    NetworkDict={}
    with open(network_yaml, "r") as stream:
        try:
            NetworkDict=yaml.safe_load(stream)
            print(NetworkDict)
        except yaml.YAMLError as exc:
            print(exc)
    print(NetworkDict['links'])
    
    g = nx.DiGraph()

    for i in NetworkDict['regions']:
        g.add_node(i['name'])

    edge_labels=[]
    for i in NetworkDict['links']:
        src=i['src']
        dst=i['dst']
        g.add_edge(src, dst, weight=2)
        edge_labels.append(i['name'])

    pos = nx.circular_layout(g)
  
    nx.draw(g,pos,node_size=500, with_labels='True')
    nx.draw_networkx_edge_labels(g,pos,edge_labels={('A','B'):'link1'
    ,('A','C'):'link2',('C','D'):'link3',('D','E'):'link5',('B','E'):'link6'
    ,('A','D'):'link7',('B','C'):'link8',('B','D'):'link4'},font_color='red')

    plt.title("HECATE DEMO SC2021 Topology")
    plt.axis('off')
    plt.show()
    time.sleep(5)
    
    print("Evaluating your current network metrics....")
    traffic_sample_df=pd.read_csv(traffic_sample)
    traffic_sample_df.columns=['traffic_class','src','dest','fsize','fdur']
    
    #print(traffic_sample_df)
    row_count=traffic_sample_df.shape[0]
    #for index in range(row_count):
        #print(traffic_sample_df.loc[index]['src'])
        #print(traffic_sample_df.loc[index]['dest'])
        #print(nx.shortest_path(g, source=traffic_sample_df.loc[index]['src'],
        #target=traffic_sample_df.loc[index]['dest'])) 
    time.sleep(3)

    print("Switch to Analysis script!")
    time.sleep(5)

    val=input("How do you want to improve your network? (0-Per Traffic Class, 1-Avg Utilization, 2-Avg Loss, 3-Avg Latency, 4-Avg-Jitter, 5-Combination)")
    print(val)

    print("Loading your Current Traffic Sample (Netflow)....")
    time.sleep(5)
    print("Start running Hecate Traffic Profiler")

  
    print("Classification started.....")
    ##############
    #print("Show Scotts graphs in hecresults notebook")
    ##########
    time.sleep(2)
    print("Hecate is matching your traffic profile with its traffic classes")

    #print("Show bar graph")##3 JS
    print("Traffic classes identified!")

    time.sleep(3)
    print("Training Hecate to find optimal TE solution")
    ### show RL training for topology
    print ("Simulating 100 Episodes to Train RL")
    print("Starting Neural Network training: (50 Episodes)..... ")
    time.sleep(3)

    testnn.run_ML()

    #Rerun network with trained RL

    nval=input("Push Hecate Model to Network?(Y)")
    print(nval)


    
    time.sleep(2)
    #lets build of ML models on our historical data
    
    print("Simulating traffic with HECATE......")
    print("results done!!!")
   
    for index in range(row_count):
        #print(traffic_sample_df.loc[index]['src'])
        #print(traffic_sample_df.loc[index]['dest'])
        print(nx.all_simple_paths(g, source=traffic_sample_df.loc[index]['src'],
        target=traffic_sample_df.loc[index]['dest'])) 
    print("Simulation with new Hecate Solution Complete!")


"""
        if (s=='A') and (d=='B'):
            linkcount1=linkcount1+1
    if (s=='B') and (d=='E'):
        linkcount6=linkcount6+1
    if (s=='A') and (d=='C'):
        linkcount2=linkcount2+1
    if (s=='C') and (d=='D'):
        linkcount3=linkcount3+1
    if (s=='D') and (d=='E'):
        linkcount5=linkcount5+1
    if (s=='B') and (d=='D'):
        linkcount4=linkcount4+1
    if (s=='A') and (d=='D'):
        linkcount7=linkcount7+1
    if (s=='B') and (d=='C'):
        linkcount8=linkcount8+1
        """

    #call netpredict to build ML models per link,
    #  since the topology is constantly changing
    # we will build ML models per link and just 
    # read in latest data to predict 5 future steps


    #call netpredict for predicting 5 steps ahead

    #netpredict_arima(hist, a,b,c)
    #link1,link2,link3 =call_netpredict_arima(10, send historical (last 10 steps, hist range))

    ##### no pretrained ML model
    #record history and build it over time

    #### pretrained



main()
#generate_traffic_profile()