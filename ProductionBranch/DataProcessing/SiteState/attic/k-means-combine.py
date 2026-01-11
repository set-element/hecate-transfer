#   k-means test
# Take space test as the core and apply time test to ammend results

from mpl_toolkits import mplot3d
import matplotlib.pyplot as plt
from matplotlib import style
style.use('fivethirtyeight')

import numpy as np
import os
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
"""
Table: flow_metadata
    src_net text,     <=
    dest_net text,    <=
    type1 count,      <= see table below for primary values
    weight1 count,    <= count instance for primary
    type2 count,      <= see table below for secondary values
    weight2 count,    <= count instance for secondary
    update_date text, <= when record was updates

type: data 0xAAA
    0x000: default, no change
    0x100: jumbo
    0x200: interact

type: time 0xBB
    0x00: default, no change
    0x10: long
    0x20: short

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
    sql = ''' INSERT INTO flow_metadata(src_net,dest_net,type1,weight1,type2,weight2,update_date)
              VALUES(?,?,?,?,?,?,?) '''

    cur = conn.cursor()
    cur.execute(sql, flow_md)
    conn.commit()
    return cur.lastrowid

def update_flowmd(conn, flow_md):
    """
    Update a table entry - if not there insert as new. Check for multiple types
       and mod the type/weight, update and return.
    Note that this is the interface where the simple data point is mapped to a 
       more complex state instance in tthe database.
    :param conn:
    :param flow_md:
    :return: True/False re change
    """
    src = flow_md[0]
    dest = flow_md[1]
    type1 = flow_md[2]
    weight1 = flow_md[3]
    type2 = flow_md[4]
    weight2 = flow_md[5]
    update_date = flow_md[6]

    ret_val = False

    rows = search_flowmd(conn, src, dest)
    if ( len(rows) > 1 ):
        print("dB return set too large, n=", len(rows))

    # if returned value is empty just insert the value since
    #  it doesn't exist
    if ( len(rows) < 1 ):
        insert_flowmd(conn, flow_md)
        ret_val = True
    else:
    # there is some result already there. update based on type1/2 values
    #  note that the row value is a tuple so we need to create a r/w object
    #  to ammend and return.
    #
        row = rows[0]
        new_value = list()
        #print(" cleared returned set: ", row)

        new_value.insert(0, row[0])
        new_value.insert(1, row[1])

        if ( row[2] == type1 ):
            new_value.insert(3, row[3] + int(weight1)) # weight1
            new_value.insert(5, row[5])                # weight2
            new_value.insert(2, type1)                 # type1
            new_value.insert(4, row[4])                # type2
        else:
            new_value.insert(5, row[5] + int(weight2)) # weight2
            new_value.insert(3, row[3])                # weight1
            new_value.insert(2, row[2])                # type1
            new_value.insert(4, type2)                 # type2

        # see if we update the time
        if ( row[6] < update_date ):
            new_value.insert(6, update_date)   
        else:
            new_value.insert(6, row[6])                # type1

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

        sip_net = get_subnet(sip)
        dip_net = get_subnet(dip)
        fixed_type = type_ + bias
        key = (sip_net,dip_net)
        
        # value = src_net,dst_net,type1,weight1,time
        if key not in reduce_dict:
            # Add a proxy type2 value and weight
            reduce_dict[key] = (key[0],key[1],fixed_type,weight,0,0,timestamp)
        else:
            # check to see if new type is the same as the old type
            if ( fixed_type == reduce_dict[key][2]):
                reduce_dict[key] = (reduce_dict[key][0], reduce_dict[key][1],reduce_dict[key][2],reduce_dict[key][3] + int(weight),reduce_dict[key][4],reduce_dict[key][5],timestamp)
            else:
                reduce_dict[key] = (str(reduce_dict[key][0]), str(reduce_dict[key][1]),reduce_dict[key][2],reduce_dict[key][3], fixed_type, int(weight), timestamp)

    # This step converts the dictionary to a set which matches the structure for database processing
    for rd in reduce_dict:
        t_ = (str(reduce_dict[rd][0]),str(reduce_dict[rd][1]),reduce_dict[rd][2],reduce_dict[rd][3],reduce_dict[rd][4],reduce_dict[rd][5],reduce_dict[rd][6]) 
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

    #read data files
    train_file=os.path.join("rawData/June20.00-01") 
    test_file=os.path.join("rawData/June20.01-02")


    # Time
    time_fields = ["dt_ms","cs_psize_ratio_norm","total_client_bytes","total_server_bytes"]
    # Space
    space_fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","total_packets","total_bytes"]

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
    time_trainframeloaded["client_velocity"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["total_client_bytes"],x["dt_ms"]), axis=1)
    time_trainframeloaded["server_velocity"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["total_server_bytes"],x["dt_ms"]), axis=1)
    time_trainframeloaded["velocity_ratio"] = time_trainframeloaded.apply(lambda x: velocity_ratio(x["client_velocity"],x["server_velocity"]), axis=1)
    # remove unwanted data
    time_trainframeloaded = time_trainframeloaded.drop(["client_velocity"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["server_velocity"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["total_client_bytes"], axis=1)
    time_trainframeloaded = time_trainframeloaded.drop(["total_server_bytes"], axis=1)

    time_testingDataDF["client_velocity"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["total_client_bytes"],x["dt_ms"]), axis=1)
    time_testingDataDF["server_velocity"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["total_server_bytes"],x["dt_ms"]), axis=1)
    time_testingDataDF["velocity_ratio"] = time_testingDataDF.apply(lambda x: velocity_ratio(x["client_velocity"],x["server_velocity"]), axis=1)
    # remove unwanted data
    time_testingDataDF = time_testingDataDF.drop(["client_velocity"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["server_velocity"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["total_client_bytes"], axis=1)
    time_testingDataDF = time_testingDataDF.drop(["total_server_bytes"], axis=1)


    '''
    #timestamp = testingDataDF_Raw[1][0]
    # test_size   : Represents the proportion of the dataset that should be included in the test split. 
    #               The default value for this parameter is set to 0.25
    # random_state: This parameter controls the shuffling applied to the data before the split. 
    #               By defining the random state we can reproduce the same split of the data across 
    #                  multiple function calls.
    # shuffle     : This parameter indicates whether the data should be shuffled before splitting.
    => This has been removed from tthe production program
    '''
    #time_trainingDataDF, x_testingDataDF = train_test_split(time_trainframeloaded, test_size=0.01, random_state=0, shuffle=True)
    #space_trainingDataDF, x_testingDataDF = train_test_split(space_trainframeloaded, test_size=0.01, random_state=0, shuffle=True)
    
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
    cluster_group = dict()     # connections per cluster

    # Structs used to track individual connections
    jumbo_pairs = dict()       # IP pairs for identified jumbo
    interact_pairs = dict()    # 
    counter = 0                # 

    # Reduce the raw data set to only those elements contained in the jumbo
    #    data set.  
    jumbo_filter = (space_tds == jumbo_proj[0])       # create T/F list for tds=(jumbo id)
    jumbo_list_raw = testingDataDF_Raw[jumbo_filter]  # apply to raw data set to get raw jumbo set data

    for line in jumbo_list_raw.iterrows(): 
        timestamp = line[1][0]
        client_ip = line[1][5]
        server_ip = line[1][7]
        key = (client_ip,server_ip)

        if key in jumbo_pairs:
            value = jumbo_pairs[key]
            value[2] = value[2] + 1
            jumbo_pairs[key] = value
        else:
            bias = 0x00 # bias is the time component of the connection, default = none
            index = line[0]
            if ( time_tds[index] == fast_proj[0] ):
                bias = 0x10

            if ( time_tds[index] == asym_proj[0] ):
                bias = 0x20

            jumbo_pairs[key] = [timestamp,bias,1]

    interact_filter = (space_tds == int_proj[0])
    interact_list_raw = testingDataDF_Raw[interact_filter]
 
    for line in interact_list_raw.iterrows(): 
        timestamp = line[1][0]
        client_ip = line[1][5]
        server_ip = line[1][7]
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

            interact_pairs[key] = [timestamp,bias,1]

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

    # jumbo_pairs now contains the set of IP addresses as a key to (timestamp,bias,weight)
    # jh => key: (client_ip,server_ip)
    # create test_set to hand off for reduction before it gets inserted into the dB
    # make sure the struct we build is the same as the database table value
    for jh in jumbo_pairs:
        x = (jh[0],jh[1],0x100,jumbo_pairs[jh][0],jumbo_pairs[jh][1],jumbo_pairs[jh][2])
        jumbo_test_set.add(x)

    for ih in interact_pairs:
        x = (ih[0],ih[1],0x200,interact_pairs[ih][0],interact_pairs[ih][1],interact_pairs[ih][2])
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


    # graph it
    fig = plt.figure('3 Cluster K-Means')
    ax = plt.axes(projection ="3d")
    xLabel = ax.set_xlabel('\nts_ms', fontsize=14, fontweight='bold', color='b')
    yLabel = ax.set_ylabel('\ncs_psize_ratio_norm',fontsize=14, fontweight='bold', color='b')
    zLabel = ax.set_zlabel('\nvelocity_ratio (client/server)',fontsize=14, fontweight='bold', color='b')
    train_out = ax.scatter3D(np.log10(space_X[0]+0.0001),space_X[1],space_X[2],c='orange',alpha=.05)
    test_out = ax.scatter3D(np.log10(space_Y[0]+0.0001),space_Y[1],space_Y[2], c=space_tds, s=15,edgecolors='black',alpha=0.75)
    #test_out = ax.scatter3D(np.exp(Y[0]),np.exp(Y[1]),np.exp(Y[2]), c=tds, s=15,edgecolors='black',alpha=0.75)

    #ax.set_xlim([-0.005,0.01])
    #ax.set_ylim([0,.0002])
    #ax.set_zlim([0,.2])
    plt.show()

main()
