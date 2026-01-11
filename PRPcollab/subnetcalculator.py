#!/usr/bin/env python3
# Use: ./subnet.py <ip/cidr>
# Alt: ./subnet.py <ip> <mask>

import sys,ipaddress, ipcalc

input_file="day01.topo"

def main():

    addr = [0, 0, 0, 0]
    mask = [0, 0, 0, 0]
    cidr = 0
    

    f= open(input_file,"r")
    #print(f.read())

    line=f.readline()
    while line != '': #not EoF
        #print(line)
        (router, name, addr, mask) = line.split('-+-')
        print(addr)
        print(mask)
        ip_addr=addr
        #IP_addr=ipaddress.ip_interface(addr)

        addr = [int(x) for x in addr.split(".")]
        mask = [int(x) for x in mask.split(".")]
        cidr = sum((bin(x).count('1') for x in mask))

        netw = [addr[i] & mask[i] for i in range(4)]
        bcas = [(addr[i] & mask[i]) | (255^mask[i]) for i in range(4)]
        print("Address: {0}".format('.'.join(map(str, addr))))
        print("Mask: {0}".format('.'.join(map(str, mask))))
        print("Cidr: {0}".format(cidr))
        print("Network: {0}".format('.'.join(map(str, netw))))
        print("Broadcast: {0}".format('.'.join(map(str, bcas))))

        addr_cidr=str(ip_addr)+str("/")+str(cidr)

        print(addr_cidr)
        print("$$$$$$$$$$$$")

        #for ip in ipcalc.Network(addr_cidr):
        #    print(str(ip))

        print("next")
        
        check='10.45.93.100'
        
        if check in ipcalc.Network(addr_cidr):
            print("+++++++++++++++++++++++++++next")

            print(name) 
        line=f.readline()


    


        """
        addr = [int(x) for x in addr.split(".")]
        cidr = int(cidr)
        mask = [( ((1<<32)-1) << (32-cidr) >> i ) & 255 for i in reversed(range(0, 32, 8))]
        elif len(sys.argv) == 3:
        addr = sys.argv[1]
        mask = sys.argv[2]
        
        addr = [int(x) for x in addr.split(".")]
        mask = [int(x) for x in mask.split(".")]
        cidr = sum((bin(x).count('1') for x in mask))
    else:
        print("Use: {0} <ip/cidr>".format(sys.argv[0]))
        print("Alt: {0} <ip> <mask>".format(sys.argv[0]))
        sys.exit(-1)
        
    netw = [addr[i] & mask[i] for i in range(4)]
    bcas = [(addr[i] & mask[i]) | (255^mask[i]) for i in range(4)]
    """
    


main()