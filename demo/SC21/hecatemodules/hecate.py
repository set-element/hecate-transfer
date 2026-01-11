#!/usr/bin/env python

####
#HECATE is a hardware-agnostic tool that uses AI to optimize TE challenges for all kinds of networks
####

import random
import time
import os
import sys
import json
import yaml


sys.path.append(os.path.join(os.path.dirname(__file__),'../'))


#from hecatemodules.HOR import class 
#from examples import 
topology_file = "examples/4nodetopo.yaml"
traffic_traces = 
health_traces = "examples/"


LBL (16) has:
128.3.0.0/16
131.243.0.0/16
198.128.24.0/21
198.128.192.0/20
198.128.208.0/20
2001:400:610::/48
2620:83:8000::/48
11:55
ORNL (50) has:
128.219.0.0/16
160.91.0.0/16
192.12.68.0/24
192.31.96.0/24
192.148.93.0/24
192.148.96.0/23
192.188.178.0/23
198.124.40.0/21
198.129.17.0/24
2620:0:2b30::/44
2620:0:2b30::/48

def start():

    print("Welcome to HECATE!")
    print("Reading your traffic traces .....")
    print("Reading your network topology")

