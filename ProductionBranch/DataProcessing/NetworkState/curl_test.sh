curl -XGET "https://el.gc1.prod.stardust.es.net:9200/stardust_perfsonar_latencybg/_search" -H 'Content-Type: application/json' -d'
{
  "query":{"bool":{"filter":[{"range":{"@timestamp":{"gte":1665437029000,"lte":1665437969000,"format":"epoch_millis"}}},{"query_string":{"analyze_wildcard":true,"query":"meta.source.hostname.keyword: lbnl50-ps-lat.es.net AND meta.destination.hostname.keyword: sunn-ps-lat.es.net"}}]}},"sort":[{"@timestamp":{"order":"desc","unmapped_type":"boolean"}},{"_doc":{"order":"desc"}}],"script_fields":{}
  
  
  
}'
