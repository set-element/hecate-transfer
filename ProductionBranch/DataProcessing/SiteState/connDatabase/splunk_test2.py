import splunklib
import splunklib.client as client
import splunklib.results as results
from datetime import datetime
HOST = "splunk-west1.es.net"
#PORT = 443
PORT = 8089
USERNAME = "security-api-user"
PASSWORD = "P;37]wiiVzsm"
TOKEN = "7a550ef927236edcb87478f1e1ceb42eca21ede7de55251699ad7165c1ec4247"
#SEARCH = """search= search index=zeek sourcetype=zeek:notice  note='E6::DNS_TransactionRate' """
SEARCH = """search index=zeek sourcetype="zeek:conn"  id.resp_h=198.129.0.0/16 conn_state=SF | stats count(host) by id.resp_h as host,id.resp_p as port"""
print("pre connect")
service = client.connect(host=HOST, port=PORT, username=USERNAME, password=PASSWORD)
print("post connect")

#SplunkQuery = input("[+]Please Enter The Your Search Query: ")
print ('...')
#searches for previous day
kwargs_oneshot = {"earliest_time": "-1h","latest_time": "now"}
#search being run
searchquery_oneshot = SEARCH
#searchquery_oneshot = SplunkQuery
#running Searching and storing results of searching
oneshotsearch_results = service.jobs.oneshot(searchquery_oneshot, **kwargs_oneshot)

# Get the results and display them using the ResultsReader
reader = results.ResultsReader(oneshotsearch_results)
print ("[-]Splunk Search Query Results: ")
for item in reader:
    print("[+]Event:\n {0}".format(item))



