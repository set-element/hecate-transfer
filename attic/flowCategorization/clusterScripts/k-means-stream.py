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

# This is the version used for image generation in the paper.
#



def get_silhouette_score(X, k):
    model = KMeans(k, random_state=37)
    model.fit(X)
    labels = model.predict(X)
    score = silhouette_score(X, labels)
    return score
 
def main():
    #read data files
    #data_file=os.path.join("../rawData/lbl-60min.csv")
    data_file=os.path.join("../rawData/global-clean3-60min.csv")
    #test_file=os.path.join("../rawData/interactiveTestSet.csv")
    #test_file=os.path.join("../rawData/global-clean3-60min-interactive.csv")
    #test_file=os.path.join("../rawData/global-clean3-60min-jumbo.csv")
    #test_file=os.path.join("../rawData/interactiveTestSet2.csv")
    #test_file=os.path.join("../rawData/ssh3.csv")
    #test_file=os.path.join("../rawData/http.csv")
    #test_file=os.path.join("../rawData/ssl.csv")
    #test_file=os.path.join("../rawData/j.csv")
    #test_file=os.path.join("../rawData/global-30min-Nov10.csv")
    test_file=os.path.join("../rawData/global-30min-Nov10.csv")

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
    fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","total_bytes"]
    #fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","client_avg_size"]
    #fields = ["client_avg_size","server_avg_size","client_velocity","server_velocity"]

    # read from opened data file and load the filtered field names into a data frame
    dataframeloaded=pd.read_csv(data_file, index_col=False, usecols=fields,na_filter=True )
    testingDataDF=pd.read_csv(test_file, index_col=False, usecols=fields,na_filter=True )
    testingDataDF_Raw=pd.read_csv(test_file, index_col=False,na_filter=True )
    component_names=pd.read_csv(data_file, nrows=0, usecols=fields).columns.values

    if ( filterOnASN ):
        # now filter data valued from the proginal data frame and place in a new one
        dataframe_filtered = dataframeloaded.query('anti_direction_as != "0" ') 
        # then remove the column since it is not useful anymore
        dataframe_filtered = dataframe_filtered.drop(columns=['anti_direction_as'])
    else:
        dataframe_filtered = dataframeloaded


    # test_size   : Represents the proportion of the dataset that should be included in the test split. 
    #               The default value for this parameter is set to 0.25
    # random_state: This parameter controls the shuffling applied to the data before the split. 
    #               By defining the random state we can reproduce the same split of the data across 
    #                  multiple function calls.
    # shuffle     : This parameter indicates whether the data should be shuffled before splitting.
    #trainingDataDF, testingDataDF = train_test_split(dataframe_filtered, test_size=0.50, random_state=0, shuffle=True)
    trainingDataDF, x_testingDataDF = train_test_split(dataframe_filtered, test_size=0.01, random_state=0, shuffle=True)
    
    # Now we have built the train/test sets, remove the date_month field
    #trainingDataDF=trainingDataDF.drop(columns=['_time'])
    #testingDataDF=testingDataDF.drop(columns=['_time'])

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
    #print(X) 

    #Y=testingDataDF
    Y=test_scaled_df
    Y=Y.dropna(axis=1)


    n_comp = 0    # number of clusters
    n_watch = 0   # current max silhouette score

    #print(" ----- SILHOUETTE START -----")
    #for k in range(3, 10, 1):
    #    sscore = get_silhouette_score(X,k)
    #    print("SIL  ",k,"  ",sscore)

    #    if ( sscore > n_watch ):
    #        n_comp = k
    #        n_watch = sscore
    
    #print("   ==> clusters =", n_comp)
    n_comp = 4
    #print(" ----- SILHOUETTE END -----\n")

    kmeans=KMeans(n_clusters=n_comp)
    kmeansoutput=kmeans.fit(X)
    kmeansoutput

    tds = kmeansoutput.predict(Y)

    # which cluster is hiding the jumbo set? Take a "known good" and 
    #   extract the clusster id from that. Data is normalized [0->1]
    # "cs_psize_ratio_norm","cs_data_ratio_norm","client_avg_size"
    #
    jumbo_test_data=[[1,1,1]]
    interactive_test_data=[[ 0.000097,0.000704,0.681]]
    tds_proj = kmeansoutput.predict(jumbo_test_data)
    int_proj = kmeansoutput.predict(interactive_test_data)
    print("Jumbo set id = ", tds_proj," Interactive: ", int_proj)

    # Structs used to track aggregate data per cluster
    cluster_group = dict()  # connections per cluster
    cluster_bytes = dict()  # bytes per cluster

    # Structs used to track individual connections
    jumbo_pairs = dict()
    interact_pairs = dict()
    counter = 0
    byte_summary = 0

    # loop over the test data set cluster assignments
    for i in tds:

        ##print("ZZZZZ",i,testingDataDF_Raw._get_values[counter])
        ##conn_total_bytes  = testingDataDF_Raw._get_values[counter][16]
        # if the asssigned cluster is "large flow", print out information
        #   based on the original un-normalized data set
        if i == tds_proj[0]:
            client_asn = testingDataDF_Raw._get_values[counter][0]
            server_asn = testingDataDF_Raw._get_values[counter][1]
            connection = testingDataDF_Raw._get_values[counter][2]
            client_ip = testingDataDF_Raw._get_values[counter][3]
            server_ip = testingDataDF_Raw._get_values[counter][5]
            k = str(client_ip) + " " + str(server_ip)

            if k in jumbo_pairs:
                jumbo_pairs[k] = jumbo_pairs[k] + 1
            else:
                jumbo_pairs[k] = 1

        #if i == int_proj[0]:
        #    client_asn = testingDataDF_Raw._get_values[counter][0]
        #    server_asn = testingDataDF_Raw._get_values[counter][1]
        #    connection = testingDataDF_Raw._get_values[counter][2]
        #    client_ip = testingDataDF_Raw._get_values[counter][3]
        #    server_ip = testingDataDF_Raw._get_values[counter][5]
        #    k = str(client_ip) + " " + str(server_ip)

        #    if k in interact_pairs:
        #        interact_pairs[k] = interact_pairs[k] + 1
        #    else:
        #        interact_pairs[k] = 1

        if i in cluster_group:
            cluster_group[i] = cluster_group[i] + 1
            #cluster_bytes[i] = cluster_bytes[i] + conn_total_bytes
        else:
            cluster_group[i] = 1
            #cluster_bytes[i] = conn_total_bytes

        counter = counter + 1
        #byte_summary = byte_summary + conn_total_bytes

    # provide some information about the test set
    for j in cluster_group:
        prop = np.round(cluster_group[j]/len(tds), 3)
        #data_prop = np.round(cluster_bytes[j]/byte_summary, 3)
        #print("     group ", j, ": ",prop,"  ",data_prop," ",cluster_group[j])
        print("     group ", j, ": ",prop,"  ",cluster_group[j])

    for jh in jumbo_pairs:
        print( jh, jumbo_pairs[jh])

    #for ih in interact_pairs:
    #    print( ih, interact_pairs[ih])
    tds == 1
    # graph it
    plt.figure('3 Cluster K-Means')
    ax = plt.axes(projection ="3d")
    #ax.scatter3D(X[0],X[1],X[2],c=kmeansoutput.labels_,alpha=.05)
    train_out = ax.scatter3D(X[0],X[1],X[2],c='orange',alpha=.05)
    test_out = ax.scatter3D(Y[0],Y[1],Y[2], c=tds, s=15,edgecolors='black',alpha=0.20)
    #ax.scatter3D(Y[0],Y[1],Y[2], c='orange', s=15,edgecolors='black',alpha=0.5)

    plt.show()

main()
