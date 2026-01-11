# sample code for communicating with the API server and interpreting
#   the results

import ipaddress
import sqlite3
from sqlite3 import Error
import logging
from configparser import ConfigParser
# for timestamp conversion - see
# https://arrow.readthedocs.io/en/latest/
import arrow 
import json
import requests
import http.client

## Configuration Data
cfg = ConfigParser()
cfg.read('sample_reader.cfg')
# logging setup and config
logging.basicConfig(format='%(asctime)s - %(message)s', datefmt='%d-%b-%y %H:%M:%S',level=logging.DEBUG)
#logging.basicConfig(format='%(asctime)s - %(message)s', datefmt='%d-%b-%y %H:%M:%S',level=logging.INFO)
#
SERVER_NAME=cfg.get('server','SERVER_NAME')
SERVER_PORT=cfg.get('server','SERVER_PORT')
SERVER_BASE=cfg.get('server','SERVER_BASE')
TIMEOUT=cfg.get('server','TIMEOUT')

METHOD=cfg.get('request','METHOD')
REQUEST=cfg.get('request','REQUEST')

# space
JUMBO = 0x100
INTERACT = 0x200
# time
LONG = 0x10
SHORT = 0x20

"""
Take input as 0xNNN and return [space,time] pair
"""
def process_type(type_n):
    return_val = list()

    if ( JUMBO & type_n == JUMBO ):
        return_val.append("JUMBO")

    if ( INTERACT & type_n == INTERACT):
        return_val.append("INTERACT")

    if ( LONG & type_n == LONG ):
        return_val.append("LONG")

    if ( SHORT & type_n == SHORT ):
        return_val.append("SHORT")

    # for now convert into a string, remove this blob of code to return a list()
    string_return = ""
    for i in return_val:
        if (len(string_return) == 0):
            string_return = i
        else:
            string_return = string_return + "_" + i

    return string_return
    #return return_val


def process_json_struct(json_line):
    # we process a list of dictionarys

    for entry in json_line:
        # each entry will be in the form :
        #  {"dest_net": S, "insert_date": S, "site": S, "src_net": S, "type1": N, "type2": N, "update_date": S, "weight1": N, "weight2": N}

        dest_net = entry["dest_net"]
        src_net = entry["src_net"]
        insert_data = entry["insert_date"]
        update_data = entry["update_date"]
        type1 = entry["type1"]
        type2 = entry["type2"]
        weight1 = entry["weight1"]
        weight2 = entry["weight2"]
        site = entry["site"]

        norm_weight1 = 0
        norm_weight2 = 0
        norm_type1 = process_type(type1)
        norm_type2 = process_type(type2)

        if ( weight1 + weight2 > 0 ):
            norm_weight1 = weight1 / (weight1 + weight2 )
            norm_weight2 = weight2 / (weight1 + weight2 )

        print(site,src_net,dest_net,norm_type1,round(norm_weight1,3),weight1,norm_type2,round(norm_weight2,3),weight2)



def main():
    
    HOST_DATA = SERVER_BASE + SERVER_NAME + ":"+ SERVER_PORT
    #HOST_DATA = SERVER_NAME + ":"+ SERVER_PORT
    print(HOST_DATA)
    http_conn = http.client.HTTPConnection(HOST_DATA, timeout=int(TIMEOUT))
    URL = HOST_DATA + REQUEST

    response = requests.get(URL)
    json_line = json.loads(response.text)
    process_json_struct(json_line) 



    return 0

if __name__ == "__main__":
    main()
