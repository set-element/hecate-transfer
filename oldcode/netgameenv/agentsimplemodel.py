import gym
import json
import datetime as dt

#On your terminal run  pip install stable-baselines
#runs on python 3

from env.agents import Node
from env.agents import Controller
from env.agents import Link
#from env.agents import DRLController



#from braess_paradox_env.agents import EnvironmentAgent

import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import random
import numpy as np
import json

""" 
agent-based model of a simple simulation sending flows from src , dest)
"""

"""
forward-class 0  Shortest possible route IGP
forward-class 1  Min delay route ->NExt 
forward-class 2  congestion-aware routing / minimize possible loss
forward-class 3  A* dynamic routing? 
forward-class 4  auto steering for on-demand hops ?
forward-class 5 DRL calculated route
formward-class6 bellman ford
forward-class 7 use label switch
maximum flow problem

Northstar controller: Streaming telemetry, detects excessive traffic drops in an LSP to find alternate path that bypasses 
the error prone path. jFlow: NorthStar consumes jFlow records to understand network traffic patterns in real time. Synthetic Probes: Lastly, 
NorthStar consumes data from synthetic probes such as RPM  (Realtime performance measurement) to get network performance 
from the perspective of an application packet traveling through the network. This perspective allows NorthStar to make
 TE decisions from an application’s perspective.
label uses edge id to use



"""



traffic_dict={'flows':[
                {'source':1,'sink':3,'flowsize':5,'forward-class':7,'label':1},
                {'source':1,'sink':3,'flowsize':5,'forward-class':7,'label':4},
                {'source':1,'sink':3,'flowsize':5,'forward-class':7,'label':5}
               
            ]}

def iteration_starts(all_nodes, all_links, ControllerA):
    #discover my topology
    print("here")
    #tell controller my nodes and links


    G=nx.DiGraph()

   
    for i in all_nodes:
        i.message_imhere()
        G.add_node(i.id,data=i)
    #build the graph in controller memory

    for l in all_links:
        G.add_edge(l.src,l.dest, weight=2)
   

    pos=nx.circular_layout(G) # positions for all nodes

    nx.draw(G,pos, with_labels=True,font_weight='bold')
    plt.show()
    ControllerA.save_topology(G)

#networkx has no function to list all edges in a path
def get_all_edges(fullpath, H, all_edges_list):
    print(fullpath)
    print(len(fullpath))

    edges_inthispath = []
    pathsize=len(fullpath)
    for n in range(pathsize-2):
        for m in range(0,pathsize-n-1):
            # Get all node pairs in path:
            for el in all_edges_list:
                if el.src==fullpath[m] and el.dest==fullpath[m+1]:
                    print("linkid: ", el.id)
                    edges_inthispath.append(el)
            #pair = H.edges(f,f+1)    #[e[i: i + 1]] #for i in range(len(e)-1)]
            #one_edge=H.edges([e[e: e + 2]] for e in range(len(fullpath)-1)])

            # Construct the combined list for path
            #combined_single_edges.append(pair)
    return edges_inthispath


def main():
    # start the network
    #Declare all agents

    ControllerA=Controller.Controller(1)
    #4 nodes
    NodeA=Node.Node(1)
    NodeB=Node.Node(2)
    NodeC=Node.Node(3)
    NodeD=Node.Node(4)

    all_nodes=[]
    all_nodes.append(NodeA)
    all_nodes.append(NodeB)
    all_nodes.append(NodeC)
    all_nodes.append(NodeD)


    #links available id, src, dest, capacity, activeflows):
    LinkA=Link.Link(1,1,2,10,0)
    LinkB=Link.Link(2,2,3,10,0)
    LinkC=Link.Link(3,4,3,10,0)
    LinkD=Link.Link(4,1,4,10,0)
    LinkE=Link.Link(5,1,3,10,0)
    LinkF=Link.Link(6,2,4,10,0)

    #Complicated topology
    """
    NodeE=Node.Node(5)
    NodeF=Node.Node(6)
    NodeG=Node.Node(7)
    NodeH=Node.Node(8)
    NodeI=Node.Node(9)
    NodeJ=Node.Node(10)
    NodeK=Node.Node(11)

    LinkF=Link.Link(6,2,4,10,0)
    LinkF=Link.Link(6,2,4,10,0)
    LinkF=Link.Link(6,2,4,10,0)
    LinkF=Link.Link(6,2,4,10,0)
    LinkF=Link.Link(6,2,4,10,0)
    LinkF=Link.Link(6,2,4,10,0)
    LinkF=Link.Link(6,2,4,10,0)
    

    """



    all_links=[]
    all_links.append(LinkA)
    all_links.append(LinkB)
    all_links.append(LinkC)
    all_links.append(LinkD)
    all_links.append(LinkE)
    all_links.append(LinkF)


    #episode starts to 100 steps

    for epi in range(10):
        print("start")
        iteration_starts(all_nodes, all_links, ControllerA)
        #Controller has a map of network in its head
    
        #now start and send flows traffic
        traffic_flows=json.dumps(traffic_dict)

      
        traffic_flows= json.loads(traffic_flows)
        #regular flows per episode
        #Make decisions per flow
        for singleflow in traffic_flows['flows']:
            print("for")
            H=nx.DiGraph()
            H=ControllerA.get_topology() #controller gets the topology available
            #check forward class before assigning path
            if singleflow['forward-class']==0:
                print("shortest route is for single flow ", singleflow)

                print(nx.shortest_path(H,singleflow['source'],singleflow['sink']))
                # add flows on each link
                path=nx.shortest_path(H,singleflow['source'],singleflow['sink'])
                pathedges=get_all_edges(path, H, all_links)
                print("#####")
                for pe in pathedges:
                    pe.add_flows(1)

            #use label switching
            if singleflow['forward-class']==7:
                print("Using label-switching for this flow ", singleflow)
                #print(nx.shortest_path(H,singleflow['source'],singleflow['sink']))
                # add flows on each link
                #path=nx.shortest_path(H,singleflow['source'],singleflow['sink'])

                ###### Switching labels dynamically at time 8
                if epi==6:
                    singleflow['label']=4


                s=0
                d=0
                for e in all_links:
                    if e.id==singleflow['label']:
                        print("using label edge for src dest:", e.src, e.dest)
                        s=e.src
                        d=e.dest

                flag=0
                savepath=[]
                for path in nx.all_simple_paths(H, singleflow['source'],singleflow['sink']):
                    #print(path[0], path[1])
                    if path[0]==s and path[1]==d and flag==0:
                        print("path found:", path)
                        savepath=path
                        flag=1
                print("Find all edges in path....")

                all_edges_inpath = get_all_edges(savepath, H, all_links)
                print("#####")
                for pe in all_edges_inpath:
                    pe.add_flows(1)
                    

            else:
                print("do nothing for this flow")

        print("######################")
        print("all active flows on all edges at time:  ", epi)
        for a in all_links:
            print("for edge id: ", a.id, "currently active flows", a.activeflows) 
            #print best path

            """
            #reward function per episodes:
            Reward fn 1:
            Congestion = number of flow per link is high ()
            Avergare congestion network = all flows
            high congestion = lead loss in network 
            Have to decrease congestion

            Reward fn 2:
            flow completion time = capacity 
            elephant (big size) /mice (small size)
            """


    

    """
    print("back")

    G=nx.DiGraph()

    G.add_node(0,data=SourceA)
    G.add_node(1,data=LinkA)
    G.add_node(2,data=RouterA)
    G.add_node(3,data=LinkB)
    G.add_node(4,data=DestinationA)
    #G.add_node(2,data=DestinationA)

    G.add_edge(0,1, weight=2)
    G.add_edge(1,2, weight=2)
    G.add_edge(2,3, weight=2)
    G.add_edge(3,4, weight=2)

    mapping={0:'Source',2:'Router',4:'Sink'}
    H=nx.relabel_nodes(G,mapping)
    nx.draw(H, with_labels=True,font_weight='bold')
    plt.show()

    #Run simulation for 10 steps (1 sec = 1 steps)
    #speed 1 packet per step
    #source generates traffic?
    #ep=episode
    
    for ep in range(0,10):
        s=np.random.poisson(10) # 20 traffic generated
        print(s)


    #new=NodeA.generate_traffic(20) #generate 20 cars

    #print(new)
    #each car has a path to follow
    #selfish car - takes shortest path
    # random car (any path added)
    # if RL take cost to weight the path....

    #destination agent captures 100 cars (add cost) 
    #
    """



main()