#   k-means test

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
    #print("Searching for: ", src_net, dest_net,type(src_net))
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
    :param conn:
    :param flow_md:
    :return: True/False re change
    """
    #print("IN UPDATE: ",flow_md)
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
        ip_m = ip + "/" + str(mask4)
        ret_val = ipaddress.IPv4Network(ip_m, strict=False).network_address

    else:
        ip_m = ip + "/" + str(mask6)
        ret_val = ipaddress.IPv6Network(ip_m, strict=False).network_address

    return ret_val

def reduce(ip_flowset):
    """
    Take a set of [IP,IP,type,weight,time] and return the reduced set based
      on networks. Intermediate stage uses dict() and IPv4/6Address to reduce, then 
      rebuild return set with regular  set() 
    :param ip_flowset: set() of flow records based on IPs
    :return: reduced set() of networks with adjusted weights
    """
    reduce_dict = dict() # temp
    return_val = set()   # returned value

    for f in ip_flowset:    
        #print("raw: ",f)
        sip = f[0]
        dip = f[1]
        type_ = f[2]
        weight = int(f[3])
        timestamp = f[4]

        sip_net = get_subnet(sip)
        dip_net = get_subnet(dip)
        key = (sip_net,dip_net)
        
        # value = src_net,dst_net,type1,weight1,time
        if key not in reduce_dict:
            # Add a proxy type2 value and weight
            reduce_dict[key] = (key[0],key[1],type_,weight,0,0,timestamp)
        else:
            #print(" . >",key,reduce_dict[key])
            # check to see if new type is the same as the old type
            if ( type_ == reduce_dict[key][2]):
                reduce_dict[key] = (reduce_dict[key][0], reduce_dict[key][1],reduce_dict[key][2],reduce_dict[key][3] + int(weight),reduce_dict[key][4],reduce_dict[key][5],timestamp)
                #print("   > new value: ",reduce_dict[key])
            else:
                reduce_dict[key] = (str(reduce_dict[key][0]), str(reduce_dict[key][1]),reduce_dict[key][2],reduce_dict[key][3], type_, int(weight), timestamp)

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
    train_file=os.path.join("../../modelData/global-train0430-0500.csv") 
    test_file=os.path.join("../../modelData/test100.csv")


    # Columns look like:
    #   dt,"anti_direction_as","client_ip","client_port","server_ip","server_port","client_serv_ratio","client_velocity","client_avg_size","server_velocity","server_avg_size","total_packets","total_bytes","total_client_packets","total_client_bytes","total_server_packets","total_server_bytes"
    # with "_time" being of the format:
    #   "2020-08-05T12:02:31.000-0700"
    #
    # Notes: anti_direction_as is the external ASN that is interacting with the NERSC ASN

    # Do we filter the record set based on ASN?
    filterOnASN = False

    # sample filters of fields for analysis
    #fields = [dt,'anti_direction_as','client_ip','client_port','server_ip','server_port','client_serv_ratio','client_velocity',
    #             'client_avg_size','server_velocity','server_avg_size','total_packets','total_bytes','total_client_packets',
    #             'total_client_bytes','total_server_packets','total_server_bytes']
    #fields = ['cs_psize_ratio_norm', 'server_velocity','client_velocity','total_packets','total_bytes',"client_avg_size","server_avg_size"]
    #fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","total_bytes"]

    # Time
    #fields = ["dt_ms","dt_ms","client_velocity","server_velocity"]
    #fields = ["dt_ms","cs_psize_ratio_norm","total_client_bytes","total_server_bytes"]
    #fields = ["dt_ms","cs_psize_ratio_norm","total_client_bytes","total_server_bytes"]
    fields = ["dt_ms","total_client_bytes","total_server_bytes","total_client_packets","total_server_packets"]
    fields2 = ["dt_ms","total_client_bytes","total_server_bytes"]
    #fields = ["dt_ms","total_client_packets","total_server_packets"]
    # Space
    #fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","client_avg_size"]

    # read from opened data file and load the filtered field names into a data frame
    component_names=pd.read_csv(train_file, nrows=0, usecols=fields).columns.values
    trainframeloaded=pd.read_csv(train_file, index_col=False, usecols=fields,na_filter=True )

    testingDataDF=pd.read_csv(test_file, index_col=False, usecols=fields,na_filter=True )
    testingDataDF_Raw=pd.read_csv(test_file, index_col=False,na_filter=True )

    # calculate velocity ratio and insert into data frame
    trainframeloaded["client_velocity"] = trainframeloaded.apply(lambda x: velocity_ratio(x["total_client_bytes"],x["dt_ms"]), axis=1)
    trainframeloaded["server_velocity"] = trainframeloaded.apply(lambda x: velocity_ratio(x["total_server_bytes"],x["dt_ms"]), axis=1)
    trainframeloaded["client_pvelocity"] = trainframeloaded.apply(lambda x: velocity_ratio(x["total_client_packets"],x["dt_ms"]), axis=1)
    trainframeloaded["server_pvelocity"] = trainframeloaded.apply(lambda x: velocity_ratio(x["total_server_packets"],x["dt_ms"]), axis=1)
    trainframeloaded["velocity_ratio"] = trainframeloaded.apply(lambda x: velocity_ratio(x["client_velocity"],x["server_velocity"]), axis=1)
    trainframeloaded["velocity_pratio"] = trainframeloaded.apply(lambda x: velocity_ratio(x["client_pvelocity"],x["server_pvelocity"]), axis=1)
    trainframeloaded = trainframeloaded.drop(["client_velocity"], axis=1)
    trainframeloaded = trainframeloaded.drop(["server_velocity"], axis=1)
    trainframeloaded = trainframeloaded.drop(["client_pvelocity"], axis=1)
    trainframeloaded = trainframeloaded.drop(["server_pvelocity"], axis=1)
    trainframeloaded = trainframeloaded.drop(["total_client_bytes"], axis=1)
    trainframeloaded = trainframeloaded.drop(["total_server_bytes"], axis=1)
    trainframeloaded = trainframeloaded.drop(["total_client_packets"], axis=1)
    trainframeloaded = trainframeloaded.drop(["total_server_packets"], axis=1)

    testingDataDF["client_velocity"] = testingDataDF.apply(lambda x: velocity_ratio(x["total_client_bytes"],x["dt_ms"]), axis=1)
    testingDataDF["server_velocity"] = testingDataDF.apply(lambda x: velocity_ratio(x["total_server_bytes"],x["dt_ms"]), axis=1)
    testingDataDF["client_pvelocity"] = testingDataDF.apply(lambda x: velocity_ratio(x["total_client_packets"],x["dt_ms"]), axis=1)
    testingDataDF["server_pvelocity"] = testingDataDF.apply(lambda x: velocity_ratio(x["total_server_packets"],x["dt_ms"]), axis=1)
    testingDataDF["velocity_ratio"] = testingDataDF.apply(lambda x: velocity_ratio(x["client_velocity"],x["server_velocity"]), axis=1)
    testingDataDF["velocity_pratio"] = testingDataDF.apply(lambda x: velocity_ratio(x["client_pvelocity"],x["server_pvelocity"]), axis=1)
    testingDataDF = testingDataDF.drop(["client_velocity"], axis=1)
    testingDataDF = testingDataDF.drop(["server_velocity"], axis=1)
    testingDataDF = testingDataDF.drop(["client_pvelocity"], axis=1)
    testingDataDF = testingDataDF.drop(["server_pvelocity"], axis=1)
    testingDataDF = testingDataDF.drop(["total_client_bytes"], axis=1)
    testingDataDF = testingDataDF.drop(["total_server_bytes"], axis=1)
    testingDataDF = testingDataDF.drop(["total_client_packets"], axis=1)
    testingDataDF = testingDataDF.drop(["total_server_packets"], axis=1)


    if ( filterOnASN ):
        # now filter data valued from the proginal data frame and place in a new one
        trainframe_filtered = trainframeloaded.query('anti_direction_as != "0" ') 
        # then remove the column since it is not useful anymore
        trainframe_filtered = trainframe_filtered.drop(columns=['anti_direction_as'])
    else:
        trainframe_filtered = trainframeloaded

    '''
    #timestamp = testingDataDF_Raw[1][0]
    # test_size   : Represents the proportion of the dataset that should be included in the test split. 
    #               The default value for this parameter is set to 0.25
    # random_state: This parameter controls the shuffling applied to the data before the split. 
    #               By defining the random state we can reproduce the same split of the data across 
    #                  multiple function calls.
    # shuffle     : This parameter indicates whether the data should be shuffled before splitting.
    '''
    #trainingDataDF, testingDataDF = train_test_split(dataframe_filtered, test_size=0.50, random_state=0, shuffle=True)
    trainingDataDF, x_testingDataDF = train_test_split(trainframe_filtered, test_size=0.01, random_state=0, shuffle=True)
    
    # normalize the data
    test_scaler = preprocessing.MinMaxScaler()
    train_scaler = preprocessing.MinMaxScaler()

    test_scaled_df = test_scaler.fit_transform(testingDataDF)
    test_scaled_df = pd.DataFrame(test_scaled_df)#, columns=numeric_fields)

    train_scaled_df = train_scaler.fit_transform(trainingDataDF)
    train_scaled_df = pd.DataFrame(train_scaled_df)#, columns=numeric_fields)

    #X=trainingDataDF
    X=train_scaled_df
    X=X.dropna(axis=1)

    #Y=testingDataDF
    Y=test_scaled_df
    Y=Y.dropna(axis=1)


    n_comp = 0    # number of clusters
    n_watch = 0   # current max silhouette score

    print(" ----- SILHOUETTE START -----")
    for k in range(3, 7, 1):
        sscore = get_silhouette_score(X,k)
        print("SIL  ",k,"  ",sscore)

        if ( sscore > n_watch ):
            n_comp = k
            n_watch = sscore
    
    print("   ==> clusters =", n_comp)
    #n_comp = 4
    print(" ----- SILHOUETTE END -----\n")

    kmeans=KMeans(n_clusters=n_comp) # create KMeans object, n_comp clusters
    kmeansoutput=kmeans.fit(X)       # fit with train (X) data
    kmeansoutput                     #  

    tds = kmeansoutput.predict(Y)    # Generate prediction using training model 
                                     #    and applying test data (Y) to it
    print(tds)
    # Which cluster is hiding the jumbo/interactive set? Take a "known good" and 
    #   extract the cluster id from that. Data is normalized [0->1]
    # "cs_psize_ratio_norm","cs_data_ratio_norm","client_avg_size"
    #
    jumbo_test_data=[[1,1,1]] # long, fast connection
    interactive_test_data=[[ 0.020097,0.000704,0.281]]
    #interactive_test_data=[[ 0.000097,0.000704,0.681]]

    tds_proj = kmeansoutput.predict(jumbo_test_data)
    int_proj = kmeansoutput.predict(interactive_test_data)
    print("Jumbo set id = ", tds_proj," Interactive: ", int_proj)

    # Structs used to track aggregate data per cluster
    cluster_group = dict()  # connections per cluster
    cluster_bytes = dict()  # bytes per cluster

    # Structs used to track individual connections
    jumbo_pairs = dict()       # IP pairs for identified ju
    interact_pairs = dict()    # 
    counter = 0                # 
    byte_summary = 0           # 

    # loop over the test data set cluster assignments
    for i in tds:

        # if the asssigned cluster is "large flow", print out information
        #   based on the original un-normalized data set
        if i == tds_proj[0]:
            timestamp = testingDataDF_Raw._get_values[counter][0]
            client_ip = testingDataDF_Raw._get_values[counter][5]
            server_ip = testingDataDF_Raw._get_values[counter][7]
            kj = (client_ip,server_ip,timestamp)

            if kj in jumbo_pairs:
                jumbo_pairs[kj] = jumbo_pairs[kj] + 1
            else:
                jumbo_pairs[kj] = 1

        if i == int_proj[0]:
            timestamp = testingDataDF_Raw._get_values[counter][0]
            client_ip = testingDataDF_Raw._get_values[counter][5]
            server_ip = testingDataDF_Raw._get_values[counter][7]
            ki = (client_ip,server_ip,timestamp)

            if ki in interact_pairs:
                interact_pairs[ki] = interact_pairs[ki] + 1
            else:
                interact_pairs[ki] = 1

        if i in cluster_group:
            cluster_group[i] = cluster_group[i] + 1
        else:
            cluster_group[i] = 1

        counter = counter + 1

    # provide some information about the test set
    for j in cluster_group:
        prop = np.round(cluster_group[j]/len(tds), 3)
        print("     group ", j, ": ",prop,"  ",cluster_group[j])

    jumbo_test_set = set()
    interact_test_set = set()

    # jumbo_pairs now contains the set of IP addresses as a key to the weight
    # jh => key: (client_ip,server_ip)
    # create test_set to hand off for reduction before it gets inserted into the dB
    # make sure the struct we build is the same as the database table value
    for jh in jumbo_pairs:
        x = (jh[0],jh[1],0x100,jumbo_pairs[jh],jh[2])
        jumbo_test_set.add(x)

    for ih in interact_pairs:
        x = (ih[0],ih[1],0x200,interact_pairs[ih],ih[2])
        interact_test_set.add(x)

    # reduce the test_set based on subnet definitions
    jumbo_red_set = reduce(jumbo_test_set )
    print("Jumbo (", tds_proj, ") reduced Set size = ", len(jumbo_red_set))
    #print(interact_test_set)
    interact_red_set = reduce(interact_test_set )
    print("Interact (", int_proj,") reduced Set size = ", len(interact_red_set))

    # now insert into the dB
    print("Starting database update ...")
    for rs in jumbo_red_set:
        update_flowmd(conn,rs)
    for rs2 in interact_red_set:
        update_flowmd(conn,rs2)
    print("Database update complete")


    # graph it
    plt.figure('3 Cluster K-Means')
    plt.title('Data Volume Clusters')
    ax = plt.axes(projection ="3d")
    #ax.title('Data Volume Clusters')
    xLabel = ax.set_xlabel('\nts_ms', fontsize=14, fontweight='bold', color='b')
    yLabel = ax.set_ylabel('\nvelocity_ratio',fontsize=14, fontweight='bold', color='b')
    zLabel = ax.set_zlabel('\nvelocity_packet_ratio (client/server)',fontsize=14, fontweight='bold', color='b')
    #train_out = ax.scatter3D(X[0],X[1],X[2],c='orange',alpha=.2)
    test_out = ax.scatter3D(np.log10(Y[0]+0.000001),Y[1],Y[2], c=tds, s=15,edgecolors='black',alpha=0.05)
    #test_out = ax.scatter3D(np.exp(Y[0]),np.exp(Y[1]),np.exp(Y[2]), c=tds, s=15,edgecolors='black',alpha=0.75)

    #ax.set_xlim([-0.005,0.01])
    #ax.set_ylim([0,.0002])
    #ax.set_zlim([0,.2])
    plt.show()

main()
