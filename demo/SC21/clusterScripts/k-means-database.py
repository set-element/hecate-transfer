#   k-means test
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

# These define the size of the data reduction buckets
mask4 = 24 # 10.1.1.0/24
mask6 = 128 # 2001:db8::1/64

# Database functions:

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
        print(e)

    return conn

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
    sql = ''' INSERT INTO flow_metadata(src_net,dest_net,update_date,s_type1,s_metric1,t_type1,t_metric1,s_type2,s_metric2,t_type2,t_metric2)
              VALUES(?,?,?,?,?,?,?,?,?,?,?) '''

    #print("INSERT: ", flow_md)
    cur = conn.cursor()
    cur.execute(sql, flow_md)
    conn.commit()
    return cur.lastrowid

def update_flowmd(conn, flow_md):
    """
    Update a table entry - if not there insert as new. Check for multiple types
       and mod the type/metric, update and return. 
    Mechanicaly the s-types are considered primary so all keying is done from them, 
       the time types and metrics are treated as seconday as they mostly inform the
       s-type behaviors. This could be trivially changed if it proves not to be useful.

    :param conn:
    :param flow_md:
    :return: True/False re change
    """
    #print("- - - - - - - - - - - - - - - - - - - - -")
    #print("IN UPDATE, DATASET: ",flow_md)
    src = flow_md[0]
    dest = flow_md[1]
    #new_update_date = flow_md[2]
    new_update_date =  int(float(flow_md[2])/10)*10 
    new_s_type = flow_md[3]
    new_s_metric = int(flow_md[4])
    new_t_type = flow_md[5]
    new_t_metric = int(flow_md[6])

    ret_val = False
    #  get src,dest value from the db
    rows = search_flowmd(conn, src, dest)

    # there should only be 1 record returnd. If >1 then do 
    #   not add to the mess and just return with unsuccessful.
    if ( len(rows) > 1 ):
        print("dB return set too large, n=", len(rows))
        return ret_val

    new_value = list()
    # if returned value is empty just insert the value since
    #  it doesn't yet exist
    if ( len(rows) < 1 ):
        new_value.insert(0,src)
        new_value.insert(1,dest)
        new_value.insert(2,new_update_date)
        new_value.insert(3,new_s_type)
        new_value.insert(4,new_s_metric)
        new_value.insert(5,new_t_type)
        new_value.insert(6,new_t_metric)
        new_value.insert(7,"")
        new_value.insert(8,0)
        new_value.insert(9,"")
        new_value.insert(10,0)
        #_flow_md = list(flow_md) # this takes care of: src_net,dest_net,update_date,s_type1,s_metric1,t_type1,t_metric1
        insert_flowmd(conn, new_value)
        ret_val = True
    else:
    # there is some result already there. update based on type1/2 values
    #  note that the row value is a tuple so we need to create a r/w object
    #  to ammend and return.
    #
        row = rows[0]     # search returns a set() of length one, scoop it out
        old_src = row[0]  # the remainder of these are referenced as variables to make
        old_dest = row[1] #   the process of adding things together much clearer.
        old_update_date = row[2]
        old_s_type1 = row[3]
        old_s_metric1 = row[4]
        old_t_type1 = row[5]
        old_t_metric1 = row[6]
        old_s_type2 = row[7]
        old_s_metric2 = row[8]
        old_t_type2 = row[9]
        old_t_metric2 = row[10]

        #new_value = list()
        #print(" updating old set: ", row)

        new_value.insert(0, src)                                  # source net
        new_value.insert(1, dest)                                 # destination net

        # see if we update the time
        if ( old_update_date < new_update_date ):
            new_value.insert(2, new_update_date)   
        else:
            new_value.insert(2, old_update_date) 

        # now remove the old record and replace it with the new one
 
        if ( new_s_type == old_s_type1 ):                         # updating primary (type1) value
            new_value.insert(3, old_s_type1)                       # s_type1
            new_value.insert(4, old_s_metric1 + int(new_s_metric)) # s_metric1
            new_value.insert(5, old_t_type1)                       # t_type1
            new_value.insert(6, old_t_metric1 + int(new_t_metric)) # t_metric1
            new_value.insert(7, old_s_type2)                       # s_type2
            new_value.insert(8, old_s_metric2)                     # s_metric2
            new_value.insert(9, old_t_type2)                       # t_type2
            new_value.insert(10, old_t_metric2)                     # t_metric2
            #print("     >> append",new_value)
        else:                                                      #
            new_value.insert(3, old_s_type1)                       # s_type1
            new_value.insert(4, old_s_metric1)                     # s_metric1
            new_value.insert(5, old_t_type1)                       # t_type1
            new_value.insert(6, old_t_metric1)                     # s_metric1
            new_value.insert(7, new_s_type)                        # s_type2
            new_value.insert(8, int(old_s_metric2) + int(new_s_metric)) # s_metric2
            new_value.insert(9, new_t_type)                        # t_type2
            new_value.insert(10, int(old_t_metric2) + int(new_t_metric)) # t_metric2
            #print("     >> new type2  ", new_value)

        # now remove the old record and replace it with the new one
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
        print(e)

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
    Take a set of [IP,IP,type,metric,time] and return the reduced set based
      on networks. Intermediate stage uses dict() and IPv4/6Address to reduce, then 
      rebuild return set with regular  set() 
    This is the first place that state is introduced so to help that a second set of
      type and metrics are introduced.

    :param ip_flowset: set() of flow records based on IPs. Single type and metric provided.
    :return: reduced set() of networks with adjusted metrics
    """
    reduce_dict = dict() # temp
    return_val = set()   # returned value

    for f in ip_flowset:    
        #print("raw: ",f)
        sip = f[0]
        dip = f[1]
        timestamp = f[2]
        s_type = f[3]
        s_metric = int(f[4])
        t_type = f[5]
        t_metric = int(f[6])

        sip_net = get_subnet(sip)
        dip_net = get_subnet(dip)
        key = (sip_net,dip_net)
        
        # Database table looks like:
        #   flow_metadata(src_net,dest_net,update_date,s_type1,s_metric1,t_type1,t_metric1,s_type2,s_metric2,t_type2,t_metric2)
        # so we build to it for consistancy 
        if key not in reduce_dict:
            # Add a proxy type2 value and s_metric
            reduce_dict[key] = (key[0],key[1],timestamp,s_type,s_metric,t_type,t_metric,"0",0,"0",0)
            #reduce_dict[key] = (key[0],key[1],timestamp,s_type,s_metric,t_type,t_metric,"stype2",0,"ttype2",0)
        else:
            # The key exists so we have some data on the net pair. Now check to
            #    see if new type is the same as the old type
            if ( s_type == reduce_dict[key][3]): 

                # Update current s/t_type1
                reduce_dict[key] = (reduce_dict[key][0],                 # src network
                                    reduce_dict[key][1],                 # dest network
                                    timestamp,                           #
                                    # set to update: type1
                                    reduce_dict[key][3],                 # bring along old s_type1
                                    reduce_dict[key][4] + int(s_metric), # add old and new s_metric1
                                    reduce_dict[key][5],                 # bring along old t_type1
                                    reduce_dict[key][6] + int(t_metric), # add old and new t_metric1
                                    # set to cary forward: type2
                                    reduce_dict[key][7],                 # bring along old s_type2
                                    reduce_dict[key][8],                 #                 s_metric2
                                    reduce_dict[key][9],                 # bring along old t_type2
                                    reduce_dict[key][10]                 #                 t_metric2
                                    )                          
            else:
                # Update/Insert s/t_type2
                reduce_dict[key] = (str(reduce_dict[key][0]),            # src network 
                                    str(reduce_dict[key][1]),            # dest network
                                    timestamp,                           #
                                    # set to cary forward: type1
                                    reduce_dict[key][3],                 # bring along old s_type1
                                    reduce_dict[key][4],                 #                 s_metric1
                                    reduce_dict[key][5],                 # bring along old t_type1
                                    reduce_dict[key][6],                 #                 t_metric1
                                    # set to update: type2
                                    s_type,                              # bring along old s_type2
                                    reduce_dict[key][8] + int(s_metric), # add old and new s_metric2
                                    t_type,                              # bring along old t_type2
                                    reduce_dict[key][10] + int(t_metric) # add old and new t_metric2
                                    )

    # This step converts the dictionary to a set which matches the structure for database processing
    for rd in reduce_dict:
        t_ = (str(reduce_dict[rd][0]),str(reduce_dict[rd][1]),
              reduce_dict[rd][2],        # timestamp
              reduce_dict[rd][3],        # s_type1
              int(reduce_dict[rd][4]),   # s_metric1
              reduce_dict[rd][5],        # t_type1
              int(reduce_dict[rd][6]),   # t_metric1
              reduce_dict[rd][7],        # s_type2
              int(reduce_dict[rd][8]),   # s_metric2
              reduce_dict[rd][9],        # t_type2
              int(reduce_dict[rd][10])   # t_metric2
             )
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

        if ( return_val < 1 and return_val != 0.00):
            return_val = 1/return_val

    return return_val

def main():
    database = r"hecate_data.db"

    # create dB connection
    conn = create_connection(database)

    #read data files - check to see if the test_file has been provided
    #  on the command line
    train_file=os.path.join("../rawData/July14.00-01") 

    if ( len(sys.argv) > 1 ):
        test_file = sys.argv[1]
    else:
        test_file=os.path.join("rawData/July14.01-02")

    # Do we filter the record set based on ASN?
    filterOnASN = False

    # Identify fields for unsupervised clustering
    # Time
    time_fields = ["dt","cs_psize_ratio_norm","total_client_bytes","total_server_bytes"]
    # Space
    space_fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","total_packets","total_bytes"]
    #s_fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","client_avg_size"]

    # read from opened data file and load the filtered field names into a data frame
    space_trainframeloaded=pd.read_csv(train_file, index_col=False, usecols=space_fields,na_filter=True )
    time_trainframeloaded=pd.read_csv(train_file, index_col=False, usecols=time_fields,na_filter=True )

    space_testingDataDF=pd.read_csv(test_file, index_col=False, usecols=space_fields,na_filter=True )
    time_testingDataDF=pd.read_csv(test_file, index_col=False, usecols=time_fields,na_filter=True )
    testingDataDF_Raw=pd.read_csv(test_file, index_col=False,na_filter=True )

    # Take raw data and compute values
    # SPACE: calculate total_bytes/total_packets for z-value
    space_trainframeloaded["ps_ds_ratio"] = space_trainframeloaded.apply(lambda x: velocity_ratio(x["total_bytes"],x["total_packets"]), axis=1)
    # remove unwanted data
    space_trainframeloaded = space_trainframeloaded.drop(["total_bytes"], axis=1)
    space_trainframeloaded = space_trainframeloaded.drop(["total_packets"], axis=1)

    space_testingDataDF["ps_ds_ratio"] = space_testingDataDF.apply(lambda x: velocity_ratio(x["total_bytes"],x["total_packets"]), axis=1)
    # remove unwanted data
    space_testingDataDF = space_testingDataDF.drop(["total_bytes"], axis=1)
    space_testingDataDF = space_testingDataDF.drop(["total_packets"], axis=1)

    # TIME: calculate velocity ratio and insert into the time data frame
    time_trainframeloaded["client_velocity"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["total_client_bytes"],x["dt"]), axis=1)
    time_trainframeloaded["server_velocity"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["total_server_bytes"],x["dt"]), axis=1)
    time_trainframeloaded["velocity_ratio"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["client_velocity"],x["server_velocity"]), axis=1)
    # remove unwanted data
    time_trainframeloaded = time_trainframeloaded.drop(["client_velocity"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["server_velocity"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["total_client_bytes"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["total_server_bytes"], axis=1)

    time_testingDataDF["client_velocity"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["total_client_bytes"],x["dt"]), axis=1)
    time_testingDataDF["server_velocity"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["total_server_bytes"],x["dt"]), axis=1)
    time_testingDataDF["velocity_ratio"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["client_velocity"],x["server_velocity"]), axis=1)
    # remove unwanted data
    time_testingDataDF = time_testingDataDF.drop(["client_velocity"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["server_velocity"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["total_client_bytes"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["total_server_bytes"], axis=1)


    # normalize all the data via MinMax Scaler
    time_test_scaler   = preprocessing.MinMaxScaler()
    space_test_scaler  = preprocessing.MinMaxScaler()
    time_train_scaler  = preprocessing.MinMaxScaler()
    space_train_scaler = preprocessing.MinMaxScaler()

    time_test_scaled_df  = time_test_scaler.fit_transform(time_testingDataDF)
    space_test_scaled_df = space_test_scaler.fit_transform(space_testingDataDF)
    time_test_scaled_df  = pd.DataFrame(time_test_scaled_df)
    space_test_scaled_df = pd.DataFrame(space_test_scaled_df)

    time_train_scaled_df  = time_train_scaler.fit_transform(time_trainframeloaded)
    space_train_scaled_df = space_train_scaler.fit_transform(space_trainframeloaded)
    time_train_scaled_df  = pd.DataFrame(time_train_scaled_df)
    space_train_scaled_df = pd.DataFrame(space_train_scaled_df)

    #X=trainingDataDF
    time_X  = time_train_scaled_df
    space_X = space_train_scaled_df
    time_X  = time_X.dropna(axis=1)
    space_X = space_X.dropna(axis=1)

    #Y=testingDataDF
    time_Y  = time_test_scaled_df
    space_Y = space_test_scaled_df
    time_Y  = time_Y.dropna(axis=1)
    space_Y = space_Y.dropna(axis=1)


    time_n_comp   = 0    # number of clusters
    space_n_comp  = 0    # number of clusters
    time_n_watch  = 0    # current max silhouette score
    space_n_watch = 0    # current max silhouette score

    print(" ----- SILHOUETTE START -----")
    print("     >> TIME")
    for k in range(3, 8, 1):
        sscore = get_silhouette_score(time_X,k)
        print("      SIL  ",k,"  ",sscore)

        if ( sscore > time_n_watch ):
            time_n_comp = k
            time_n_watch = sscore
    
    print("   ==> clusters =", time_n_comp)

    print("     >> SPACE")
    for k in range(3, 8, 1):
        sscore = get_silhouette_score(space_X,k)
        print("      SIL  ",k,"  ",sscore)

        if ( sscore > space_n_watch ):
            space_n_comp = k
            space_n_watch = sscore
    
    print("   ==> clusters =", space_n_comp)
    print(" ----- SILHOUETTE END -----\n")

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
    cluster_group = dict()  # connections per cluster

    # Structs used to track individual connections
    jumbo_pairs = dict()       # IP pair + timestamp for key
    interact_pairs = dict()    # IP pair + timestamp for key 
    counter = 0                #  

    # Reduce the raw data set to only those elements contained in the jumbo
    #    data set.  
    jumbo_filter = (space_tds == jumbo_proj[0])       # create T/F list for tds=(jumbo id)
    jumbo_list_raw = testingDataDF_Raw[jumbo_filter]  # apply to raw data set to get raw jumbo set data

    # For these loops the {key} value looks like:
    #    [timestamp,weight,bias,bias_weight]
    #
    for line in jumbo_list_raw.iterrows(): 
        timestamp = line[1][0]
        client_ip = line[1][5]
        server_ip = line[1][7]
        key = (client_ip,server_ip)

        index = line[0]
        bias = 0x00
        if ( time_tds[index] == fast_proj[0] ):
            bias = 0x10
        if ( time_tds[index] == asym_proj[0] ):
            bias = 0x20

        if key in jumbo_pairs:
            value = jumbo_pairs[key]
            value[1] = value[1] + 1   # adjust the key weight
            if ( (bias > 0x00) and (value[2] == bias) ): # adjust bias weight
                value[3] = value[3] + 1

            jumbo_pairs[key] = value
        else:
            jumbo_pairs[key] = [timestamp,1,bias,1]

    interact_filter = (space_tds == int_proj[0])
    interact_list_raw = testingDataDF_Raw[interact_filter]
 
    for line in interact_list_raw.iterrows(): 
        timestamp = line[1][0]
        client_ip = line[1][5]
        server_ip = line[1][7]
        key = (client_ip,server_ip)

        index = line[0]
        bias = 0x00
        if ( time_tds[index] == fast_proj[0] ):
            bias = 0x10
        if ( time_tds[index] == asym_proj[0] ):
            bias = 0x20

        if key in interact_pairs:
            value = interact_pairs[key]
            value[1] = value[1] + 1
            if ( (bias > 0x00) and (value[2] == bias) ): # adjust bias weight
                value[3] = value[3] + 1

            interact_pairs[key] = value
        else:
            interact_pairs[key] = [timestamp,1,bias,1]

    # This is for distribution data and is not critical for headless operation
    for i in space_tds:
        if i in cluster_group:
            cluster_group[i] = cluster_group[i] + 1
        else:
            cluster_group[i] = 1

        counter = counter + 1

    # provide some information about the test set
    print("         group   percent count")
    print("        ------- ----------------")
    for j in cluster_group:
        prop = np.round(cluster_group[j]/len(space_tds), 3)
        print("           ", j, ": ",prop,"  ",cluster_group[j])
    print("        ------- ----------------\n")

    jumbo_test_set = set()
    interact_test_set = set()

    # jumbo_pairs now contains the set of IP addresses as a key to (timestamp,weight,bias,bias_weight)
    # jh => key: (client_ip,server_ip)
    # create test_set to hand off for reduction before it gets inserted into the dB
    # make sure the struct we build is the same as the database table value
    for jh in jumbo_pairs:
        #x = (jh[0],jh[1],0x100,jumbo_pairs[jh][0],jumbo_pairs[jh][1],jumbo_pairs[jh][2])
        x = (jh[0],jh[1],jumbo_pairs[jh][0],0x100,jumbo_pairs[jh][1],jumbo_pairs[jh][2],jumbo_pairs[jh][3])
        jumbo_test_set.add(x)

    for ih in interact_pairs:
        x = (ih[0],ih[1],interact_pairs[ih][0],0x200,interact_pairs[ih][1],interact_pairs[ih][2],interact_pairs[ih][3])
        interact_test_set.add(x)

    # reduce the test_set based on subnet definitions
    jumbo_red_set = reduce(jumbo_test_set )
    print("Jumbo", jumbo_proj, "size:", len(jumbo_pairs), "; reduced Set size = ", len(jumbo_red_set))
    interact_red_set = reduce(interact_test_set )
    print("Interact", int_proj,"size:", len(interact_pairs), "; reduced Set size = ", len(interact_red_set))

    # now insert into the dB
    for rs in jumbo_red_set:
        update_flowmd(conn,rs)
    for rs2 in interact_red_set:
        update_flowmd(conn,rs2)

        update_flowmd(conn,rs2)
    print("Database update complete")

    ## graph it
    #plt.figure('3 Cluster K-Means')
    #plt.title('Data Volume Clusters')
    #ax = plt.axes(projection ="3d")
    ##ax.title('Data Volume Clusters')
    #xLabel = ax.set_xlabel('\ncs_psize_ratio_norm', fontsize=14, fontweight='bold', color='b')
    #yLabel = ax.set_ylabel('\ncs_data_ratio_norm',fontsize=14, fontweight='bold', color='b')
    #zLabel = ax.set_zlabel('\nclient_avg_size',fontsize=14, fontweight='bold', color='b')

    ##train_out = ax.scatter3D(X[0],X[1],X[2],c='orange',alpha=.02)
    #test_out = ax.scatter3D(Y[0],Y[1],Y[2], c=tds, s=15,edgecolors='black',alpha=0.20)

    ##ax.set_xlim([-0.005,0.02])
    ##ax.set_ylim([0,.2])
    ##ax.set_zlim([0,.2])
    #plt.show()

main()
