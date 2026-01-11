import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__),'../'))
from renderers import pce_sr_renderer


def main():

    print("Hecate Started....")
    print("_______________________")


    #read in real flows

    #load GNN
    #module.load
    #load RL
    #module.load

    
    #read in topology file

    optimizefor=input("What do you want to optimize for (1)Delay, (2)Loss, (3)Jitter or (4)Utilization?:")
    print(optimizefor)

    #calculate path ways and generate list
    print("New Paths calculated")

    print("###")
    print("calling renderer......")
    #call renderers
    src="LBNL"
    dest="ANL"
    label_list="LBNL, STAR, ANL"
    pce_sr_renderer.PCERenderer(src,dest, label_list)

main()