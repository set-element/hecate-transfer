import ipaddress

mask4 = 24 # 10.1.1.0/24
mask6 = 128 # 2001:db8::1/64


def version(ip):
    return ipaddress.ip_address(ip).version


def get_subnet(ip):

    ret_val = 0
    # mask based on version
    if version(ip) == 4:
        ip_m = ip + "/" + str(mask4)
        ret_val = ipaddress.IPv4Network(ip_m, strict=False).network_address

    else:
        ip_m = ip + "/" + str(mask6)
        ret_val = ipaddress.IPv6Network(ip_m, strict=False).network_address

    return ret_val

#
# Take a set of [IP,IP,weight] and return the reduced set based
#   on networks.
#
def reduce(ip_flowset):

    ret_val = dict()

    for f in ip_flowset:    
        #print(f)
        sip = f[0]
        dip = f[1]
        weight = f[2]

        sip_net = get_subnet(sip)
        dip_net = get_subnet(dip)
        key = (sip_net,dip_net)
        
        if key not in ret_val:
            ret_val[key] = weight
        else:
            ret_val[key] = ret_val[key] + weight
           
    return ret_val


def main():

    ip_4 = "192.168.3.4"
    ip_6 = "2001:db8::1"

    ipfs = ( ("192.168.3.4","192.170.2.3",4),  ("192.168.3.4","192.170.2.5",5), ("192.161.3.4","192.190.9.3",2))

    #print( version(ip_4) )
    #print( version(ip_6) )
    get_subnet(ip_4)
    get_subnet(ip_6)

    # the reduce() function returns a dict() with snet and dnet as IPV4Address objects in case we 
    #   want to do something with them later. Just str() the values when we hand them off...
    # 
    new_data = reduce(ipfs)
    print("Raw data: ")
    print(ipfs)
    print("Processed data: ")
    print(new_data)

if __name__ == '__main__':
    main()
    
