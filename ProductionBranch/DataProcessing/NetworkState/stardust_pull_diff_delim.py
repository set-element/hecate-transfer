from elasticsearch import Elasticsearch
import json 
import sys
  
query_router = sys.argv[1]
HOST_QUERY =  "meta.source.hostname.keyword: " + query_router + " AND meta.destination.hostname.keyword: *\-ps\-lat.es.net"
 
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
                     "gte":"1665436029000",
                     "lte":"1665437969000",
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

## this will loop over the latency record objects - each 'i' is it's own record
latency_count = 0
latency_sum = 0

for i in res["hits"]["hits"]:
    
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
    start_q = query['start_time']
    end_q = query['end_time']

    mean_val = data['latency']['mean']
    sd_val = data['latency']['stddev']

    packet_lost = data['packets']['lost']
    packet_loss = data['packets']['loss']
    packet_reorder = data['packets']['reordered']
    packet_dupe = data['packets']['duplicated']

    latency_count = latency_count + 1
    latency_sum = latency_sum + float(mean_val)

    print(source, dest, start_q, end_q, mean_val, sd_val, packet_lost, packet_reorder,packet_dupe)
    
print("AVG LATENCY: ", latency_sum, latency_count,latency_sum/latency_count)
