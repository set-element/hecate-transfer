from elasticsearch import Elasticsearch
import json 
import sys

import sqlite3
from sqlite3 import Error

import arrow

  
query_router1 = sys.argv[1]
query_router2 = sys.argv[2]

HOST_QUERY =  "meta.source.hostname.keyword: " + query_router1 + " AND meta.destination.hostname.keyword: " + query_router2

def time_convert(human_time):
    """
    Take human readable time from command line and return unix time equiv
    :param human_time: format 2022-02-09T00:00:00Z
    :return: ISO 8601 format date/time string
    """ 
    return_time = "YYYY-MM-DDTHH:MM:SS-04"

    try:
        arrow_time = arrow.get(human_time)
    except arrow.parser.ParserError as e:
        logging.error(e)
        return return_time

    # round to minute value and convert to string
    return_time = arrow_time.floor('minute').format()
    return return_time


def create_connection(db_file):
    """ create a database connection to the SQLite database
        specified by db_file
    :param db_file: database file
    :return: Connection object or None
    """
    conn = None
    try:
        conn = sqlite3.connect(db_file)
    except Error as e:
        logging.error(e)

    return conn


def insert_record(conn, flow_md):
    """
    Create a new entry into the flow_metadata table. Will overwrite table value.
    :param conn: database conn
    :param flow_md: flow md record
    :return: lastrowid
    """
    #print("INSERTING: ", flow_md)
    sql = ''' INSERT INTO nethealth(src,dest,time,latency_mean,latency_sd,packet_lost,packet_reorder,packet_dupe)
              VALUES(?,?,?,?,?,?,?,?) '''

    cur = conn.cursor()
    cur.execute(sql, flow_md)
    conn.commit()
    return cur.lastrowid

 
es = Elasticsearch(["https://el.gc1.prod.stardust.es.net:9200"], request_timeout=60)
res = es.search( body={
   "script_fields":{},
   "size":10000,
   "scroll":"2s",
   "query":{
      "bool":{
         "filter":[
            {
               "range":{
                  "@timestamp":{
                     "gte":"1665471600000",
                     "lte":"1665903600000",
                     "format":"epoch_millis"
                  }
               }
            },
            {
                "query_string": {
                  "analyze_wildcard": True,
                  #"query": "meta.source.hostname.keyword: lbnl50\-ps\-lat.es.net AND meta.destination.hostname.keyword: chic\-ps\-lat.es.net"
                  #"query": "meta.source.hostname.keyword: lbnl59\-ps\-lat.es.net AND meta.destination.hostname.keyword: *\-ps\-lat.es.net"
                  "query": HOST_QUERY
                }
            }
         ]
      }
   }
}, index="stardust_perfsonar_latencybg")


conn_write = create_connection("nethealth_data.db")


## this will loop over the latency record objects - each 'i' is it's own record
latency_count = 0
latency_sum = 0

for i in res["hits"]["hits"]:
   
    data_insert = list() 
    #print("start element loop ----------------------------------")
    #for element in i["_source"]:
        #print("element",element, " eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee")
    #    print("LOOP element: ",element,"     ",i["_source"][element])

    data = i["_source"]["result"]
    metadata = i["_source"]["test"]["spec"]
    query = i["_source"]["pscheduler"]

    #for t in data:
    #    print("DATA: ",t,data[t])

    #for m in metadata:
    #    print("METADATA: ",m,metadata[m])


    source = metadata['source']
    dest = metadata['dest']
    start_q = time_convert(query['start_time'])
    end_q = time_convert(query['end_time'])

    mean_val = data['latency']['mean']
    sd_val = data['latency']['stddev']

    packet_lost = data['packets']['lost']
    packet_loss = data['packets']['loss']
    packet_reorder = data['packets']['reordered']
    packet_dupe = data['packets']['duplicated']

    latency_count = latency_count + 1
    latency_sum = latency_sum + float(mean_val)

    data_insert.insert(0,source)
    data_insert.insert(1,dest)
    data_insert.insert(2,start_q)
    data_insert.insert(3,float(mean_val))
    data_insert.insert(4,float(sd_val))
    data_insert.insert(5,int(packet_lost))
    data_insert.insert(6,int(packet_reorder))
    data_insert.insert(7,int(packet_dupe))

    insert_record(conn_write,data_insert)

    print(source, dest, start_q, end_q, mean_val, sd_val, packet_lost, packet_reorder,packet_dupe)
    
print("AVG LATENCY: ", latency_sum, latency_count,latency_sum/latency_count)
