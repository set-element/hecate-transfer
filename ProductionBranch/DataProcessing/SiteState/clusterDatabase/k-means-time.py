"""
Program function is to read data in from SQLite database, cluster via unsupervised
k-means, then write out the consolidated traffic type data to another database
"""
from mpl_toolkits import mplot3d
import matplotlib.pyplot as plt
from matplotlib import style
style.use('fivethirtyeight')

import numpy as np
import os
import sys
import pandas as pd

from scipy.stats import multivariate_normal as mvn
from scipy.stats import multivariate_normal
from scipy import stats

from sklearn import preprocessing
from sklearn.mixture import GaussianMixture
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.model_selection import train_test_split
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

import ipaddress
import sqlite3
from sqlite3 import Error
import logging
from configparser import ConfigParser
# for timestamp conversion - see
# https://arrow.readthedocs.io/en/latest/
import arrow 

## Configuration Data
cfg = ConfigParser()
cfg.read('k-means-time.cfg')

# logging setup and config: for production run with logging=INFO
logging.basicConfig(format='%(asctime)s - %(message)s', datefmt='%d-%b-%y %H:%M:%S',level=logging.DEBUG)
#logging.basicConfig(format='%(asctime)s - %(message)s', datefmt='%d-%b-%y %H:%M:%S',level=logging.INFO)
#
# Database config
CONN_INPUT_DIR=cfg.get('database','CONN_INPUT_DIR')
CONN_INPUT_DATABASE=cfg.get('database','CONN_INPUT_DATABASE')
CONN_DATATABLE=cfg.get('database','CONN_DATATABLE')
CONN_DATABASE_SPACE_SQL_FROM=cfg.get('query','CONN_DATABASE_SPACE_SQL_FROM')
CONN_DATABASE_SPACE_SQL_WHERE=cfg.get('query','CONN_DATABASE_SPACE_SQL_WHERE')
CONN_DATABASE_TIME_SQL_FROM=cfg.get('query','CONN_DATABASE_TIME_SQL_FROM')
CONN_DATABASE_TIME_SQL_WHERE=cfg.get('query','CONN_DATABASE_TIME_SQL_WHERE')

CLUSTER_OUTPUT_DIR=cfg.get('database','CLUSTER_OUTPUT_DIR')
CLUSTER_OUTPUT_DATABASE=cfg.get('database','CLUSTER_OUTPUT_DATABASE')
CLUSTER_DATATABLE=cfg.get('database','CLUSTER_DATATABLE')

# These define the size of the data reduction buckets
mask4=cfg.get('subnet','mask4')
mask6=cfg.get('subnet','mask6')

SITE_ID=cfg.get('query','SITE_ID')

# Database functions:
"""
Table: flow_metadata
    src_net text,     <=
    dest_net text,    <=
    type1 count,      <= see table below for primary values
    weight1 count,    <= count instance for primary
    type2 count,      <= see table below for secondary values
    weight2 count,    <= count instance for secondary
    update_date text, <= when record was updates
    server_site text, <= text designator for the server site
    client_site text  <= text designator for the client site

type: data 0xAAA
    0x000: default, no change : 
    0x100: jumbo              : 256
    0x200: interact           : 512

type: time 0xBB
    0x00: default, no change  :
    0x10: long                : 16
    0x20: short               : 32

    So long jumbo is 0x110 = 272

"""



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

def generic_search(conn, sql):
    """
    Generic search function 
    :param conn: database conn
    :param sql: fully formed SQL statement to be run on conn
    :return: results
    """

    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()

    # list object
    return rows

def search_flowmd(conn, src_net, dest_net):
    """
    Look for a flow value in the flow_metadata table and return results
    :param conn: database conn
    :param src_net, dest_net
    :return: results
    """
    cur = conn.cursor()
    cur.execute("SELECT * from flow_metadata WHERE src_net=? AND dest_net=?", (src_net,dest_net,))
    rows = cur.fetchall()

    return rows


def delete_flowmd(conn, src_net, dest_net):
    """
    Look for a flow value in the flow_metadata table and delete results
    :param conn: database conn
    :param src_net: source address/net
    :param dest_net: destination address/net
    :return: none
    """
    cur = conn.cursor()
    cur.execute("DELETE FROM flow_metadata WHERE src_net=? AND dest_net=?",(src_net,dest_net,))

def insert_flowmd(conn, flow_md):
    """
    Create a new entry into the flow_metadata table. Will overwrite table value.
    :param conn: database conn
    :param flow_md: flow md record
    :return: lastrowid
    """
    sql = ''' INSERT INTO flow_metadata(src_net,dest_net,type1,weight1,type2,weight2,update_date,insert_date,server_site,client_site)
              VALUES(?,?,?,?,?,?,?,?,?,?) '''

    cur = conn.cursor()
    cur.execute(sql, flow_md)
    conn.commit()
    return cur.lastrowid


def reconcile_flowmd(new_record,database_record):
    """
    Function to hold the record update logic.
    :param new_record: new flow md record
    :param database_record: flow md recordfrom the db 
    :return: reconciled flow md record 
             {src,dest,type1,weight1,type2,weight2,update timestamp,insert_timestamp,site}
    """
    match_counter = 0
    # database record comes to us as an unmutable tuple() so
    #  we turn it into something more useful
    database_record = list(database_record)

    # This might make it a little slower, but at the cost of my
    #    sanity otherwise.
    new_type1 = new_record[2]
    new_type2 = new_record[4]
    db_type1 = database_record[2]
    db_type2 = database_record[4]

    if ( new_type1 == db_type1):
        database_record[3] = database_record[3] + int(new_record[3]) # weight1
        match_counter = match_counter + 1

    if ( new_type1 == db_type2):
        database_record[5] = database_record[5] + int(new_record[3]) # weight2
        match_counter = match_counter + 1

    # only do something if there is a field to process
    if ( new_record[5] > 0 ):

        if ( new_type2 == db_type1):
            database_record[3] = database_record[3] + int(new_record[5]) # weight1
            match_counter = match_counter + 1

        if ( new_type2 == db_type2):
            database_record[5] = database_record[5] + int(new_record[5]) # weight2
            match_counter = match_counter + 1

    # At this point if there has not been a match and weight2=0 then we add the 
    # type2 record to the database entry
    if ( match_counter == 0 and database_record[5] == 0 ):
        database_record[4] = new_type1
        database_record[5] = int(new_record[5]) # weight2
        
    # see if we update the time
    if ( float(database_record[6]) < new_record[6]):
        database_record[6] = new_record[6]

    # we do not need to set insert_timestamp and site data since it comes 
    #   free with the original database_record


    return database_record


def update_flowmd(conn, flow_md):
    """
    Update a table entry - if not there insert as new. Check for multiple types
       and mod the type/weight, update and return.
    Note that this is the interface where the simple data point is mapped to a 
       more complex state instance in the database.
    :param conn:
    :param flow_md:
    :return: True/False re change
    """
    src = flow_md[0]
    dest = flow_md[1]
    ret_val = False

    rows = search_flowmd(conn, src, dest)
    if ( len(rows) > 1 ):
        logging.error("dB return set too large, n=%s", len(rows))
        return ret_val

    # if returned value is empty just insert the value since
    #  it doesn't exist
    if ( len(rows) < 1 ):
        insert_flowmd(conn, flow_md)
        ret_val = True
    else:
        # take database lookup data - there is only one row per
        #   the test above, but we still get a list of tuple types
        #   so get rid of the list
        row = rows[0]
        new_value = reconcile_flowmd(flow_md,row)

        delete_flowmd(conn, src, dest)
        insert_flowmd(conn, new_value)
        ret_val = True

    return ret_val

# Address reduction functions:
def version(ip):
    """
    Return IP version 
    :param ip: IP like string
    :return: integer version
    """
    version = 0

    try:
        version = ipaddress.ip_address(ip).version
    except ValueError as e:
        logging.error(e)

    return version

def get_subnet(ip):
    """
    Trim address object to defined size
    :param ip: IP like string
    :return: IPv4/6Address type
    """
    ret_val = 0
    # mask based on version
    if version(ip) == 4:
        ip_m = str(ip) + "/" + str(mask4)
        ret_val = ipaddress.IPv4Network(ip_m, strict=False).network_address

    else:
        ip_m = str(ip) + "/" + str(mask6)
        ret_val = ipaddress.IPv6Network(ip_m, strict=False).network_address

    return ret_val

def reduce(ip_flowset):
    """
    Take a set of [IP,IP,type,timestamp,bias,weight] and return the reduced set based
      on networks. Intermediate stage uses dict() and IPv4/6Address to reduce, then 
      rebuild return set with regular  set() 
    :param ip_flowset: set() of flow records based on IPs
    :return: reduced set() of networks with adjusted weights
    """
    reduce_dict = dict() # temp
    return_val = set()   # returned value

    for f in ip_flowset:   
        sip = f[0]
        dip = f[1]
        type_ = f[2]
        timestamp = f[3]
        bias = f[4]
        weight = int(f[5])
        timestamp2 = f[6]
        server_site = f[7]
        client_site = f[8]

        sip_net = get_subnet(sip)
        dip_net = get_subnet(dip)
        fixed_type = type_ + bias
        key = (sip_net,dip_net)
        
        # value = src_net,dst_net,type1,weight1,time
        if key not in reduce_dict:
            # Add a proxy type2 value and weight
            reduce_dict[key] = (key[0],key[1],fixed_type,weight,0,0,timestamp,timestamp2,server_site,client_site)
        else:
            # check to see if new type is the same as the old type
            if ( fixed_type == reduce_dict[key][2]):
                reduce_dict[key] = (reduce_dict[key][0], reduce_dict[key][1],reduce_dict[key][2],reduce_dict[key][3] + int(weight),reduce_dict[key][4],reduce_dict[key][5],timestamp,timestamp2,server_site,client_site)
            else:
                reduce_dict[key] = (str(reduce_dict[key][0]), str(reduce_dict[key][1]),reduce_dict[key][2],reduce_dict[key][3], fixed_type, int(weight), timestamp,timestamp2,server_site,client_site)

    # This step converts the dictionary to a set which matches the structure for database processing
    for rd in reduce_dict:
        t_ = (str(reduce_dict[rd][0]),str(reduce_dict[rd][1]),reduce_dict[rd][2],reduce_dict[rd][3],reduce_dict[rd][4],reduce_dict[rd][5],reduce_dict[rd][6],reduce_dict[rd][7],reduce_dict[rd][8],reduce_dict[rd][9]) 
        return_val.add(t_)
           
    return return_val

def get_silhouette_score(X, k):
    """
    Calculate silhouette score based on a given data set X and cluster count k. To speed up
        the calculation, we have a set sample size of 1k for data sets of >1k points.

    :param X: data set
    :param k: centroid count
    :return: score value
    """
    model = KMeans(k, random_state=37)
    model.fit(X)
    labels = model.predict(X)

    if (X.size > 1000):
        test_sample_size = 1000
    else:
        test_sample_size = X.size

    score = silhouette_score(X, labels,sample_size=test_sample_size)
    return score

def velocity_ratio(client_velocity,server_velocity):
    """
    Calculate the normalized ratio of the client/server velocity and return
    :param client_velocity: already calculated. total_bytes/total_time(ms)
    :param server_velocity: already calculated. total_bytes/total_time(ms)
    :return: normalized ratio of C/S
    """

    return_val = 0.00
    if ( server_velocity != 0.00 ):
        return_val = client_velocity/server_velocity

        if ( return_val != 1 and return_val != 0.00):
            return_val = 1/return_val

    return return_val


def time_convert(human_time):
    """
    Take human readable time from command line and return unix time equiv
    :param human_time: format 2022-02-09T00:00:00Z
    :return: unix time string
    """ 
    return_time = "0000000000"

    try:
        arrow_time = arrow.get(human_time)
    except arrow.parser.ParserError as e:
        logging.error(e)
        return return_time

    return_time = arrow_time.format('X')
    return return_time

def quit_program():
    logging.debug("Data set size zero - quitting run")
    exit()

def main():

    # create dB connections
    conn_read = create_connection(CONN_INPUT_DIR + "/" + CONN_INPUT_DATABASE)
    conn_write = create_connection(CLUSTER_OUTPUT_DIR + "/" + CLUSTER_OUTPUT_DATABASE)

    # read table headers from metadata 
    # component_names = list( pd.read_sql_query("SELECT * from {} LIMIT 0".format(CLUSTER_DATATABLE), conn_read) )
    #
    # Time: time_fields = ["dt","cs_psize_ratio_norm","total_client_bytes","total_server_bytes"]
    # Space: space_fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","total_packets","total_bytes"]

    if(len(sys.argv) == 4):
        # set values from command line which overwrites the values read from the config file
        SITE_ID = str(sys.argv[1])
        START_TIME = time_convert(str(sys.argv[2]))
        END_TIME = time_convert(str(sys.argv[3]))
        logging.debug("START_TIME: %s", START_TIME)
        CONN_DATABASE_SPACE_SQL_WHERE = " WHERE start_time_sec > " + START_TIME + " AND start_time_sec < " + END_TIME + " AND server_site_id='" 
        CONN_DATABASE_TIME_SQL_WHERE = " WHERE start_time_sec > " + START_TIME + " AND start_time_sec < " + END_TIME + " AND server_site_id='" 

        #logging.debug("XX CONN_DATABASE_SPACE_SQL_WHERE %s", CONN_DATABASE_SPACE_SQL_WHERE)

    # train SQL
    SQL_SPACE_TRAIN = CONN_DATABASE_SPACE_SQL_FROM + " " + CONN_DATATABLE + " " + CONN_DATABASE_SPACE_SQL_WHERE + SITE_ID + "'"
    SQL_TIME_TRAIN = CONN_DATABASE_TIME_SQL_FROM + " " + CONN_DATATABLE + " " + CONN_DATABASE_TIME_SQL_WHERE + SITE_ID + "'"
    # test SQL
    SQL_SPACE_TEST = CONN_DATABASE_SPACE_SQL_FROM + " " + CONN_DATATABLE + " " + CONN_DATABASE_SPACE_SQL_WHERE + SITE_ID + "'" 
    SQL_TIME_TEST = CONN_DATABASE_TIME_SQL_FROM + " " + CONN_DATATABLE + " " + CONN_DATABASE_TIME_SQL_WHERE + SITE_ID + "'" 

    # jumbo/interactive table
    SQL_RAW_LOOKUP = "SELECT start_time_sec,client_ip,server_ip,server_site_id,client_site_id FROM " + CONN_DATATABLE + " " + CONN_DATABASE_SPACE_SQL_WHERE + SITE_ID + "' " 

    # read from opened data file and load the filtered field names into a data frame
    logging.debug("loading training set")
    space_trainframeloaded = pd.read_sql_query(SQL_SPACE_TRAIN, conn_read)
    time_trainframeloaded = pd.read_sql_query(SQL_TIME_TRAIN, conn_read)

    logging.debug("loading test set")
    space_testingDataDF = pd.read_sql_query(SQL_SPACE_TEST, conn_read)
    time_testingDataDF = pd.read_sql_query(SQL_TIME_TEST, conn_read)

    # table for looking up test data post-clustering
    logging.debug("loading raw set")
    testingDataDF_Raw = pd.read_sql_query(SQL_RAW_LOOKUP, conn_read)

    logging.debug("TRAIN space size: %s", space_trainframeloaded.size)
    logging.debug("TRAIN time size: %s", time_trainframeloaded.size)
    logging.debug("TEST space size: %s", space_testingDataDF.size)
    logging.debug("TEST time size: %s", time_testingDataDF.size)

    if ( space_trainframeloaded.size == 0 ):
        quit_program()

    # Take raw data and compute values
    logging.debug("Processing data start")
    # SPACE: calculate total_bytes/total_packets for z-value
    space_trainframeloaded["ps_ds_ratio"] = space_trainframeloaded.apply(lambda x: velocity_ratio(x["total_bytes"],x["total_packets"]), axis=1)
    # remove unwanted data
    space_trainframeloaded = space_trainframeloaded.drop(["total_bytes"], axis=1)
    space_trainframeloaded = space_trainframeloaded.drop(["total_packets"], axis=1)

    logging.debug("Processing data : space velocity, clear data")
    space_testingDataDF["ps_ds_ratio"] = space_testingDataDF.apply(lambda x: velocity_ratio(x["total_bytes"],x["total_packets"]), axis=1)
    # remove unwanted data
    space_testingDataDF = space_testingDataDF.drop(["total_bytes"], axis=1)
    space_testingDataDF = space_testingDataDF.drop(["total_packets"], axis=1)

    logging.debug("Processing data : train time velocity")
    # TIME: calculate velocity ratio and insert into the time data frame
    time_trainframeloaded["client_velocity"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["total_client_bytes"],x["dt"]), axis=1)
    time_trainframeloaded["server_velocity"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["total_server_bytes"],x["dt"]), axis=1)
    time_trainframeloaded["velocity_ratio"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["client_velocity"],x["server_velocity"]), axis=1)
    # remove unwanted data
    logging.debug("Processing data : train clear c/s velocity and byte data")
    time_trainframeloaded = time_trainframeloaded.drop(["client_velocity"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["server_velocity"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["total_client_bytes"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["total_server_bytes"], axis=1)

    logging.debug("Processing data : test time velocity ")
    time_testingDataDF["client_velocity"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["total_client_bytes"],x["dt"]), axis=1)
    time_testingDataDF["server_velocity"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["total_server_bytes"],x["dt"]), axis=1)
    time_testingDataDF["velocity_ratio"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["client_velocity"],x["server_velocity"]), axis=1)
    logging.debug("Processing data : test clear c/s velocity and byte data")
    # remove unwanted data
    time_testingDataDF = time_testingDataDF.drop(["client_velocity"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["server_velocity"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["total_client_bytes"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["total_server_bytes"], axis=1)

    logging.debug("Processing data : normalize via minmax")
    # normalize all the data via MinMax Scaler
    time_test_scaler   = preprocessing.MinMaxScaler()
    space_test_scaler  = preprocessing.MinMaxScaler()
    time_train_scaler  = preprocessing.MinMaxScaler()
    space_train_scaler = preprocessing.MinMaxScaler()

    logging.debug("Processing data : fit test transform")
    time_test_scaled_df  = time_test_scaler.fit_transform(time_testingDataDF)
    space_test_scaled_df = space_test_scaler.fit_transform(space_testingDataDF)
    time_test_scaled_df  = pd.DataFrame(time_test_scaled_df)
    space_test_scaled_df = pd.DataFrame(space_test_scaled_df)

    logging.debug("Processing data : fit train transform")
    time_train_scaled_df  = time_train_scaler.fit_transform(time_trainframeloaded)
    space_train_scaled_df = space_train_scaler.fit_transform(space_trainframeloaded)
    time_train_scaled_df  = pd.DataFrame(time_train_scaled_df)
    space_train_scaled_df = pd.DataFrame(space_train_scaled_df)

    logging.debug("Processing data : train clean n/a")
    #X=trainingDataDF
    time_X  = time_train_scaled_df
    space_X = space_train_scaled_df
    time_X  = time_X.dropna(axis=1)
    space_X = space_X.dropna(axis=1)

    logging.debug("Processing data : test clean n/a")
    #Y=testingDataDF
    time_Y  = time_test_scaled_df
    space_Y = space_test_scaled_df
    time_Y  = time_Y.dropna(axis=1)
    space_Y = space_Y.dropna(axis=1)

    logging.debug("Processing data end")

    time_n_comp   = 0    # number of clusters
    space_n_comp  = 0    # number of clusters
    time_n_watch  = 0    # current max silhouette score
    space_n_watch = 0    # current max silhouette score

    logging.debug(" ----- SILHOUETTE START -----")
    logging.debug("     >> TIME")
    for k in range(3, 8, 1):
        sscore = get_silhouette_score(time_X,k)
        logging.debug("      SIL  %s  %s",k,sscore)

        if ( sscore > time_n_watch ):
            time_n_comp = k
            time_n_watch = sscore
    
    logging.debug("   ==> clusters =%s", time_n_comp)

    logging.debug("     >> SPACE")
    for k in range(3, 8, 1):
        sscore = get_silhouette_score(space_X,k)
        logging.debug("      SIL  %s  %s",k,sscore)

        if ( sscore > space_n_watch ):
            space_n_comp = k
            space_n_watch = sscore
    
    logging.debug("   ==> clusters = %s", space_n_comp)
    logging.debug(" ----- SILHOUETTE END -----\n")

    time_kmeans=KMeans(n_clusters=time_n_comp)      # create KMeans object, n_comp clusters
    space_kmeans=KMeans(n_clusters=space_n_comp)    # create KMeans object, n_comp clusters
    time_kmeansoutput=time_kmeans.fit(time_X)       # fit with train (X) data
    space_kmeansoutput=space_kmeans.fit(space_X)    # fit with train (X) data
    time_kmeansoutput                               #   
    space_kmeansoutput                              #  

    time_tds = time_kmeansoutput.predict(time_Y)    # Generate prediction using training model 
                                                    #    and applying test data (Y) to it
    space_tds = space_kmeansoutput.predict(space_Y) # Generate prediction using training model 
                                                    #    and applying test data (Y) to it

    '''
    # From here on the space values are used to define the set of values that get 
    #    modified routing information. Time values are used to augment that data
    #    but are not designed to be used by themselves.
    #
    # Which cluster is hiding the jumbo/interactive set? Take a "known good" and 
    #   extract the cluster id from that. Data is normalized [0->1]
    # "cs_psize_ratio_norm","cs_data_ratio_norm","client_avg_size"
    #
    '''
    jumbo_test_data=[[1,1,1]]
    interactive_test_data=[[ 0.000097,0.000704,0.681]]
    long_fast=[[1,1,1]]
    short_highpacket=[[ 0.020097,0.000704,0.281]]

    jumbo_proj = space_kmeansoutput.predict(jumbo_test_data)        # jumbo flow  
    int_proj   = space_kmeansoutput.predict(interactive_test_data)    # interactive flow
    fast_proj  = time_kmeansoutput.predict(long_fast)                # long lived, asymmetric
    asym_proj  = time_kmeansoutput.predict(short_highpacket)         # short, asymetric
    
    # Structs used to track aggregate data per cluster
    cluster_group = dict()     # connections per cluster

    # Structs used to track individual connections
    jumbo_pairs = dict()       # IP pairs for identified jumbo
    interact_pairs = dict()    # 
    counter = 0                # 

    # Reduce the raw data set to only those elements contained in the jumbo
    #    data set. Jumbo_proj is a single value. 
    jumbo_filter = (space_tds == jumbo_proj[0])       # create T/F list for tds=(jumbo id)
    jumbo_list_raw = testingDataDF_Raw[jumbo_filter]  # apply to raw data set to get raw jumbo set data

    # iterate over the jumbo list
    for line in jumbo_list_raw.iterrows(): 
        
        timestamp = line[1]['start_time_sec']
        client_ip = line[1]['client_ip']
        server_ip = line[1]['server_ip']
        server_site      = line[1]['server_site_id']
        client_site      = line[1]['client_site_id']
        key = (client_ip,server_ip)

        if key in jumbo_pairs:
            # if the key is already there, just increment the counter
            value = jumbo_pairs[key]
            value[2] = value[2] + 1
            jumbo_pairs[key] = value
        else:
            # key is not there, so gen a new record which will look like [1644283313.059, 32, 2]
            # bias is the time component of the connection, default = none
            bias = 0x00 
            # for the time_tds data we have index = timestamp
            index = line[0]

            # time_tds is an array of the time cluster type, fast_proj is just the cluster number
            #   assigned to the fast_proj type. Same with asym_proj.
            if ( time_tds[index] == fast_proj[0] ):
                bias = 0x10

            if ( time_tds[index] == asym_proj[0] ):
                bias = 0x20

            # Update record: note that we have lost state here for the temporal data which is unfortunate.
            #  at the cost of a more complex data struct we could do some sort of state data here.
            jumbo_pairs[key] = [timestamp,bias,1,server_site,client_site]

    interact_filter = (space_tds == int_proj[0])
    interact_list_raw = testingDataDF_Raw[interact_filter]
 
    for line in interact_list_raw.iterrows(): 
        timestamp = line[1]['start_time_sec']
        client_ip = line[1]['client_ip']
        server_ip = line[1]['server_ip']
        server_site      = line[1]['server_site_id']
        client_site      = line[1]['client_site_id']
        key = (client_ip,server_ip)

        if key in interact_pairs:
            value = interact_pairs[key]
            value[2] = value[2] + 1
            interact_pairs[key] = value
        else:
            bias = 0x00      # default
            index = line[0]  # 
            if ( time_tds[index] == fast_proj[0] ):
                bias = 0x10  # long lived

            if ( time_tds[index] == asym_proj[0] ):
                bias = 0x20  # short lived

            interact_pairs[key] = [timestamp,bias,1,server_site,client_site]

    # This is for distribution data and is not critical for headless operation
    for i in space_tds:
        if i in cluster_group:
            cluster_group[i] = cluster_group[i] + 1
        else:
            cluster_group[i] = 1

        counter = counter + 1

    # provide some information about the test set
    logging.debug("         group   percent count")
    logging.debug("        ------- ----------------")
    for j in cluster_group:
        prop = np.round(cluster_group[j]/len(space_tds), 3)
        logging.debug("           %s:    %s  %s", j, prop,cluster_group[j])
    logging.debug("        ------- ----------------\n")

    jumbo_test_set = set()
    interact_test_set = set()

    # jumbo_pairs now contains the set of IP addresses as a key to (timestamp,bias,weight)
    # jh => key: (client_ip,server_ip)
    # create test_set to hand off for reduction before it gets inserted into the dB
    # make sure the struct we build is the same as the database table value
    for jh in jumbo_pairs:
        # client_ip,server_ip,JUMBO_INDICATOR,timestamp,bias identifier,counter,server_site,client_site
        x = (jh[0],jh[1],0x100,jumbo_pairs[jh][0],jumbo_pairs[jh][1],jumbo_pairs[jh][2],jumbo_pairs[jh][0],jumbo_pairs[jh][3],jumbo_pairs[jh][4])
        jumbo_test_set.add(x)

    for ih in interact_pairs:
        x = (ih[0],ih[1],0x200,interact_pairs[ih][0],interact_pairs[ih][1],interact_pairs[ih][2],interact_pairs[ih][0],interact_pairs[ih][3],interact_pairs[ih][4])
        interact_test_set.add(x)

    # reduce the test_set based on subnet definitions
    jumbo_red_set = reduce(jumbo_test_set)
    logging.debug("Jumbo %s size: %s ; redued Set size: %s", jumbo_proj, len(jumbo_pairs), len(jumbo_red_set))
    interact_red_set = reduce(interact_test_set)
    logging.debug("Interact %s size: %s ; reduced Set size: %s", int_proj,len(interact_pairs),len(interact_red_set))

    # now insert into the dB
    for rs in jumbo_red_set:
        update_flowmd(conn_write,rs)
    for rs2 in interact_red_set:
        update_flowmd(conn_write,rs2)


    # graph it
    #fig = plt.figure('3 Cluster K-Means')
    #ax = plt.axes(projection ="3d")
    #xLabel = ax.set_xlabel('\nts_ms', fontsize=14, fontweight='bold', color='b')
    #yLabel = ax.set_ylabel('\ncs_psize_ratio_norm',fontsize=14, fontweight='bold', color='b')
    #zLabel = ax.set_zlabel('\nvelocity_ratio (client/server)',fontsize=14, fontweight='bold', color='b')
    #train_out = ax.scatter3D(np.log10(space_X[0]+0.0001),space_X[1],space_X[2],c='orange',alpha=.05)
    #test_out = ax.scatter3D(np.log10(space_Y[0]+0.0001),space_Y[1],space_Y[2], c=space_tds, s=15,edgecolors='black',alpha=0.75)

    ##ax.set_xlim([-0.005,0.01])
    ##ax.set_ylim([0,.0002])
    ##ax.set_zlim([0,.2])
    #plt.show()

main()
