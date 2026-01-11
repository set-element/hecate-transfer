from elasticsearch import Elasticsearch
import json 
   
es = Elasticsearch(["https://el.gc1.prod.stardust.es.net:9200"], request_timeout=60)
search_result = es.search( body={
   "size":1000,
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
                  "query": "meta.source.hostname.keyword: lbnl50\-ps\-lat.es.net AND meta.destination.hostname.keyword: sunn\-ps\-lat.es.net"
                  #"query": "meta.source.hostname.keyword: lbnl59\-ps\-lat.es.net AND meta.destination.hostname.keyword: *\-ps\-lat.es.net"
                }
            }
         ]
      }
   }
}, index="stardust_perfsonar_latencybg")

hits = search_result.get("hits", {}).get("hits", [])
scroll_size = len(hits)
print(scroll_size)
#print(search_result)
while scroll_size > 0:
    print("#")
    scroll_id = search_result.get('_scroll_id', None)
    search_result = es.scroll(scroll_id=scroll_id, scroll='1m')
    new_hits = search_result.get("hits", {}).get("hits", [])
    hits.append(new_hits)
    scroll_size = len(new_hits)
