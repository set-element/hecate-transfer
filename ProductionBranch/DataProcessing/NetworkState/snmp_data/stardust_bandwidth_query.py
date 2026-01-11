import json
import sqlite3
import sys
from sqlite3 import Error

import arrow
from elasticsearch import Elasticsearch

#query_router = sys.argv[1]
query_circuit_id = "chat-cr6::2/1/c31/1" # sys.argv[2]
cid = "ESNET-Z11683"
start_time = 1668455879044 #sys.argv[3]
end_time = 1668542279044  #sys.argv[4]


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
res_in = es.search( search_type="query_then_fetch",ignore_unavailable="true",index="sd_public_interfaces",query={"bool":{"filter":[{"range":{"start":{"gte":start_time,"lte":end_time}}},{"query_string":{"analyze_wildcard":"true","query":"meta.circuits.id:\"" + cid + "\""}}]}},aggs={"2":{"date_histogram":{"field":"start","min_doc_count":0,"extended_bounds":{"min":start_time,"max":end_time},"format":"epoch_millis","fixed_interval":"60000ms"},"aggs":{"1":{"sum":{"field":"values.in_bits.delta","script":"_value / (60000 / 1000)"}}}}} )
#res_in = es.search( search_type="query_then_fetch",ignore_unavailable="true",index="sd_public_interfaces",query={"bool":{"filter":[{"range":{"start":{"gte":start_time,"lte":end_time}}},{"query_string":{"analyze_wildcard":"true","query":"meta.id:\"" + query_circuit_id + "\""}}]}},aggs={"2":{"date_histogram":{"field":"start","min_doc_count":0,"extended_bounds":{"min":start_time,"max":end_time},"format":"epoch_millis","fixed_interval":"60000ms"},"aggs":{"1":{"sum":{"field":"values.in_bits.delta","script":"_value / (60000 / 1000)"}}}}} )
res_out = es.search( search_type="query_then_fetch",ignore_unavailable="true",index="sd_public_interfaces",query={"bool":{"filter":[{"range":{"start":{"gte":start_time,"lte":end_time}}},{"query_string":{"analyze_wildcard":"true","query":"meta.id:\"" + query_circuit_id + "\""}}]}},aggs={"2":{"date_histogram":{"field":"start","min_doc_count":0,"extended_bounds":{"min":start_time,"max":end_time},"format":"epoch_millis","fixed_interval":"60000ms"},"aggs":{"1":{"sum":{"field":"values.out_bits.delta","script":"_value / (60000 / 1000)"}}}}} )
#res_in = es.search( search_type="query_then_fetch",ignore_unavailable="true",index="sd_public_interfaces",body= {"size":0,"query":{"bool":{"filter":[{"range":{"start":{"gte":start_time,"lte":end_time}}},{"query_string":{"analyze_wildcard":"true","query":"meta.id:\"" + query_circuit_id + "\""}}]}},"aggs":{"2":{"date_histogram":{"field":"start","min_doc_count":0,"extended_bounds":{"min":start_time,"max":end_time},"format":"epoch_millis","fixed_interval":"60000ms"},"aggs":{"1":{"sum":{"field":"values.in_bits.delta","script":"_value / (60000 / 1000)"}}}}}} )


conn_write = create_connection("nethealth_data.dbx")


## this will loop over the latency record objects - each 'i' is it's own record
latency_count = 0
latency_sum = 0

for i in res_in["aggregations"]["2"]["buckets"]:
     print(i['key'],i['1']['value']) #, "DATA:",res["aggregations"]["2"]["buckets"][i])
    #print("start element loop ----------------------------------")
    #for element in i["_source"]:
        #print("element",element, " eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee")
    #    print("LOOP element: ",element,"     ",i["_source"][element])

    #for t in data:
    #    print("DATA: ",t,data[t])

    #for m in metadata:
    #    print("METADATA: ",m,metadata[m])
print(res_in)
    
