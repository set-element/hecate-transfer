#!/usr/bin/env python


from jsonrpclib import Server
from pprint import pprint as pp
from multiprocessing import Process
import multiprocessing
import SocketServer
import SimpleHTTPServer
from threading import Thread
import json
import os
import re
import signal
import ast
import sys
import socket
from time import sleep
import subprocess
import argparse
import pyeapi
import getopt
import copy
import optparse
import errno
import collections
import multiprocessing
import multiprocessing.queues
from  __builtin__ import any as b_any
import requests
from flask import Flask, render_template, request

##  Can add as many commands as you want here.

C = "show isis database detail"

### Program Variables.  #############################################

###  System has a 1 second wait at end - so switch doesn't blow.

COMMANDS = [C]
CONTROLLER_IP = '192.168.1.2'
DEADTIMECOUNTER = 1
DEADTIMETIMER = 0.5
BGP_LU_Peer = 'xxx.xxx.xxx.xxx'

#####################################################################

def parse_args(argv):
    nodes = []
    hostname_list = []
    switches = []
    switch_dict = {}
    switch_dict = {}
    parser = optparse.OptionParser()  
    parser.add_option('-u', help='Username. Mandatory option', dest='username', action='store')
    parser.add_option('-p', help='Password. Mandatory option', dest='password', action='store')
    parser.add_option('-r', help='explicit refresh rate running the command. By default the programs sets the system default refresh to 1 second,', dest='refresh_rate', type=int, default=1, action='store')
    parser.add_option('-a', help='One hostname (or IP address) of the ISIS DB Poll switch. Mandatory option with single argument', dest='hostnames', action='store')
    (opts, args) = parser.parse_args()
    mandatories = ['username', 'password', 'hostnames']
    for m in mandatories:
        if not opts.__dict__[m]:
            print "mandatory option is missing\n"
            parser.print_help()
            print "\n\n"
            exit(-1)
    hostname_list = opts.hostnames.split(',')
    for IPorHM in hostname_list:
        switch = connect (opts.username, opts.password, IPorHM)
        switches.append(switch)
    switch_dict = {k: v for k, v in zip(hostname_list, switches)}
    return opts.refresh_rate,switch_dict, hostname_list






if __name__ == "__main__":
	refresh_rate, switches, hostname_list  = parse_args(sys.argv[1:])
	print "\n\nStarting....Label Gathering and Webserver.....\n\n"
	#start the controller as a separate proceses
	

	######
	#REMOVE this

	backend_flask_instance = None
	flask_backend_process = multiprocessing.Process(None, _worker,"async web interface listener")
	flask_backend_process.start()
	p1 = Get_SIDs_DICTS()
	p2 = AddRemoveRoutes()
	p1.start()
	p2.start()
	###
	try:
		while True:
		   pass
	except KeyboardInterrupt:
		controller_ip = CONTROLLER_IP
		r = requests.post('http://' + str(controller_ip) + ':5000', files={'command': (None, 'neighbor '+str(BGP_LU_Peer)+  ' teardown 2')})
		sleep(.5)
		print " \n\n Hard Clearing the Controller BGP peering Session"
		p1.terminate()
		p2.terminate()
		flask_backend_process.terminate()
		backend_flask_instance = None
		print "\n\n Exiting the Program........ \n\n"
		sys.exit(0)


#run using: python sr_demo.py -u <eAPI username> -p <eAPI password> -a <ISIS DB Topology Export Router IP>
