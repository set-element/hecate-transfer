"""
description:
    this script is a simple splunk search query using the splunk python SDK for automating mass query and day to day task

    arguments [2] are the start date/time and stop date/time in the form: YYYY-MM-DDTHH:MM:SSZ 

    'oneshot' type splunk search is a blocking call which will not return till the data aquisition is complete

    authentication via  ~/.splunkrc:
        # Splunk Enterprise host (default: localhost)
        host=splunk.example.com
        # Splunk Enterprise admin port (default: 8089)
        port=8089
        # Splunk Enterprise username
        username=[api-user]
        # Splunk Enterprise password
        password=[password]
        # Access scheme (default: https)
        scheme=https
        # Your version of Splunk Enterprise
        version=8.0

    https://docs.splunk.com/DocumentationStatic/PythonSDK/1.6.16/results.html
"""
from asyncio.log import logger
import sys,os
import sqlite3
from sqlite3 import Error
import splunklib.results as results
import splunklib.client as client

# logging setup and config
import logging
logging.basicConfig(format='%(asctime)s - %(message)s', datefmt='%d-%b-%y %H:%M:%S',level=logging.INFO)

# scoop up the splunk utill stuff
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "."))

try:
    from utils import parse
except ImportError:
    raise Exception("Add the SDK repository to your PYTHONPATH to run the examples "
                "(e.g., export PYTHONPATH=~/splunk-sdk-python.")

start_time=sys.argv[1]
end_time=sys.argv[2]

LOCAL_DATABASE="site_conn.db"
ASN = 50   # ORNL
SITE_ID = "ORNL"
#ASN = 16   # LBNL
#SITE_ID = "LBNL"
#ASN = 43 # BNL
#SITE_ID="BNL"
#ASN = 513  # CERN
#SITE_ID = "CERN"
#ASN = 683  # ANL
#SITE_ID = "ANL"
#ASN = 3152 # FNAL
#SITE_ID = "FNAL"

ASN_LIST = [50,16,43,513,683,3152]
ASN_LOOKUP = {50:"ORNL",16:"LBNL",43:"BNL",513:"CERN",683:"ANL",3152:"FNAL"}
SRC_ASN = ""
DEST_ASN = ""
c = 1

for n in ASN_LIST:
   SRC_ASN = SRC_ASN + " src_sysnum = " + str(n)
   DEST_ASN = DEST_ASN + " dest_sysnum = " + str(n)
   if ( c < len(ASN_LIST)):
       SRC_ASN = SRC_ASN + " OR "
       DEST_ASN = DEST_ASN + " OR "

   c = c + 1

SEARCH = """search index=netflow protoid = 6 (""" + SRC_ASN + """) AND (""" + DEST_ASN + """)

| eval dest_ip_preclean =if( isnull(dest_ip) ,  spath( _raw,"dest_ip{0}"),dest_ip)
| eval src_ip_preclean =if( isnull(src_ip) ,  spath( _raw,"src_ip{0}"),src_ip)
| eval dest_ip_clean = if( dest_ip_preclean = "0.0.0.0",  spath( _raw,"dest_ip{1}"),dest_ip_preclean)
| eval src_ip_clean = if( src_ip_preclean = "0.0.0.0",  spath( _raw,"src_ip{1}"),src_ip_preclean)

| eval server=if(src_port<dest_port, "src", "dest")
| eval server_ip=if(server="src", src_ip_clean, dest_ip_clean)
| eval client_ip=if(server="dest", src_ip_clean, dest_ip_clean)
| eval server_bytes=if(server="src", 0, bytes_in)
| eval client_bytes=if(server="dest", 0, bytes_in)
| eval server_port=if(server="src",src_port,dest_port)
| eval client_port=if(server="dest",src_port,dest_port)
| eval server_packets=if(server="src",0,packets_in)
| eval client_packets=if(server="dest",0,packets_in)
| eval server_sysnum=if(server="src",src_sysnum,dest_sysnum)
| eval client_sysnum=if(server="dest",src_sysnum,dest_sysnum)

| eval index=tostring(client_ip) + ":" + tostring(client_port) + ":" + tostring(server_ip) + ":" + tostring(server_port)

| eventstats max(flow_end_time_milli) as end_time by index
| eventstats min(flow_start_time_milli) as start_time by index
| eventstats sum(server_bytes) as total_server_bytes by index
| eventstats sum(server_packets) as total_server_packets by index
| eventstats sum(client_packets) as total_client_packets by index
| eventstats sum(client_bytes) as total_client_bytes by index

| eval dt = (end_time - start_time)/1000
| eval start_time_sec = start_time/1000
| eval total_packets = total_client_packets + total_server_packets
| eval total_bytes = total_client_bytes + total_server_bytes
| eval server_avg_size = if(total_server_packets>0,round(total_server_bytes/total_server_packets,0),0)
| eval client_avg_size = if(total_client_packets>0,round(total_client_bytes/total_client_packets,0),0)
| eval client_velocity = if(dt>0,round(total_client_bytes/dt,1),0)
| eval server_velocity = if(dt>0,round(total_server_bytes/dt,1),0)
| eval cs_data_ratio = if(total_server_bytes>0,round(total_client_bytes/total_server_bytes,3),0)
| eval cs_data_ratio_norm = if(cs_data_ratio<1 AND cs_data_ratio!=0,round(1/cs_data_ratio,5),cs_data_ratio)
| eval cs_psize_ratio = if(server_avg_size>0,round(client_avg_size/server_avg_size,5),0)
| eval cs_psize_ratio_norm = if(cs_psize_ratio<1 AND cs_psize_ratio!=0,round(1/cs_psize_ratio,5),cs_psize_ratio)

| where total_client_packets > 5 AND total_server_packets > 5
| dedup index

| table start_time_sec,dt,client_sysnum,server_sysnum,index,client_ip,client_port,server_ip,server_port,
        cs_data_ratio,cs_data_ratio_norm, cs_psize_ratio,cs_psize_ratio_norm,client_velocity,client_avg_size,server_velocity,server_avg_size,
        total_packets,total_bytes,total_client_packets,total_client_bytes,total_server_packets,total_server_bytes
"""

class QuickSearch:
    def __init__(self):
        self.opts = parse(sys.argv[1:], {}, ".splunkrc")

        self.conn = self.open_database()
        self.cur = self.set_cursor()
        self.service = self.check_connection()
        self.query_results = self.splunk_search(self.service)
        self.out_raw_list = self.parse_xml(self.query_results)
        self.commit_data()
        return

    # SQLite functionality  
    def open_database(self):
        """ create a database connection to the SQLite database
            specified by db_file
        :param db_file: database file
        :return: Connection object or None
        """
        conn = None
        try:
            conn = sqlite3.connect(LOCAL_DATABASE)
        except Error as e:
            logging.CRITICAL(e)

        return conn

    def set_cursor(self):
        """ create a cursor object from the database connection
        :param: None/self
        :return: Cursor object or None
        """
        cur = None
        cur = self.conn.cursor()
        return cur

    def process_line(self,result):
        """ take a line from splunk (dictionary), parse and convert values, then
                add to a list that gets dumped to the database.
        :param: dictionary containing key:value data 
        :result: list prepared for db insertion
        """
        return_line = list()

        # since there are more fields in the result than being used, we check against >22
        if (len(result) > 22):

            client_site_id = ASN_LOOKUP[ int(result["client_sysnum"]) ]
            server_site_id = ASN_LOOKUP[ int(result["server_sysnum"]) ]
            
            return_line.insert(0,client_site_id)
            return_line.insert(1,server_site_id)
            return_line.insert(2,float(result["start_time_sec"]))
            return_line.insert(3,float(result["dt"]))
            return_line.insert(4,int(result["client_sysnum"]))
            return_line.insert(5,int(result["server_sysnum"]))
            return_line.insert(6,result["client_ip"])
            return_line.insert(7,int(result["client_port"]))
            return_line.insert(8,result["server_ip"])
            return_line.insert(9,int(result["server_port"]))
            return_line.insert(10,float(result["cs_data_ratio_norm"]))
            return_line.insert(11,float(result["cs_psize_ratio_norm"]))
            return_line.insert(12,float(result["client_velocity"]))
            return_line.insert(13,float(result["client_avg_size"]))
            return_line.insert(14,float(result["server_velocity"]))
            return_line.insert(15,float(result["server_avg_size"]))
            return_line.insert(16,int(result["total_packets"]))
            return_line.insert(17,int(result["total_bytes"]))
            return_line.insert(18,int(result["total_client_packets"]))
            return_line.insert(19,int(result["total_client_bytes"]))
            return_line.insert(20,int(result["total_server_packets"]))
            return_line.insert(21,int(result["total_server_bytes"]))
        else:
            logging.debug("Line processing length error: %s", result)

        return return_line

    def insert_line(self,data):
        """ take a processed list() and insert into db
        :param: list for inserting, created by process_line()
        :result: success/fail
        """

        sql = """ INSERT INTO site_conn(client_site_id,server_site_id,start_time_sec,dt,client_sysnum,server_sysnum,client_ip,client_port,server_ip,server_port,cs_data_ratio_norm,cs_psize_ratio_norm,client_velocity,client_avg_size,server_velocity,server_avg_size,total_packets,total_bytes,total_client_packets,total_client_bytes,total_server_packets,total_server_bytes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) """    
        ret_val = 0

        # make sure that the data we are inserting is complete - the number here is just
        #   the count of arguments for the insert
        if ( len(data) == 22 ):
            self.cur.execute(sql, data)
        else:
            # Data size mismatch for DB insert
            ret_val = 1

        return ret_val

    def commit_data(self):
        """ issue a commit() on the conn db object
        :param: self
        :result: success/fail
        """
        ret_val = 0
        self.conn.commit()
        return ret_val

    # Splunk related functionality
    def check_connection(self):
        """
        initialize your splunk service connection with your password and username
        """
        logger.info("start connection")
        try:
            service = client.connect(**self.opts.kwargs)
        except Error as e:
            logger.error("auth/conn error: %s",e)
            exit()

        logger.info("connection complete")
        return service

    def splunk_search(self, service):
        """
        # initialized the one shot splunk search
        """
        # sample start/stop times: 2022-02-08T19:52:48Z
        # count:0 returns all results
        # timeout: The number of seconds to keep this search after processing has stopped. 
        kwargs_oneshot = {"earliest_time": start_time,"latest_time": end_time, "count":0, "timeout":600}
        #kwargs_oneshot = {"earliest_time": start_time,"latest_time": end_time, "count":0, "timeout":360}
        logger.info("start search; start: %s  end: %s",kwargs_oneshot["earliest_time"],kwargs_oneshot["latest_time"])

        # run blocking search
        query_results = service.jobs.oneshot(SEARCH, **kwargs_oneshot)

        logger.info("search complete") 
        return query_results

    
    def parse_xml(self, res):
        """
        # parse the XML raw output of the splunk query to one liner output
        """
        out_raw_list =[]

        logger.info("parse XML start")
        reader = results.ResultsReader(res)
        record_count = 0
        error_count = 0
        logger.info("parse XML result loop begin")
        for result in reader:
            if isinstance(result, dict):
                record_count = record_count + 1
                # Process the result and insert into dB
                t_result = self.process_line(result)
                error_count = error_count + self.insert_line(t_result)

            elif isinstance(result, results.Message):
                logger.info("Parse XML message: %s", result)

        logger.info("records processed: %s", record_count) 
        logger.info("records error: %s", error_count) 


def main():
    # extract auth info from the ~/.splunkrc file
    opts = parse(sys.argv[1:], {}, ".splunkrc")

    logger.debug("Launching main ...")
    qs = QuickSearch()
    return

if __name__ == "__main__":
    main()

