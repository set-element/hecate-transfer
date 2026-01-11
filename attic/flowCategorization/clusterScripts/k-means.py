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
from sklearn.datasets.samples_generator import make_blobs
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
    #read file
    #data_file=os.path.join("../rawData/lbl-60min.csv")
    data_file=os.path.join("../rawData/global-clean3-60min.csv")
    #test_file=os.path.join("../rawData/interactiveTestSet.csv")
    #test_file=os.path.join("../rawData/global-clean3-60min-interactive.csv")
    #test_file=os.path.join("../rawData/global-clean3-60min-jumbo.csv")
    #test_file=os.path.join("../rawData/interactiveTestSet2.csv")
    #test_file=os.path.join("../rawData/ssh3.csv")
    #test_file=os.path.join("../rawData/http.csv")
    #test_file=os.path.join("../rawData/ssl.csv")
    test_file=os.path.join("../rawData/j.csv")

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
    fields = ["cs_psize_ratio_norm","cs_data_ratio_norm","client_avg_size"]
    #fields = ["client_avg_size","server_avg_size","client_velocity","server_velocity"]

    # read from opened data file and load the filtered field names into a data frame
    dataframeloaded=pd.read_csv(data_file, index_col=False, usecols=fields,na_filter=True )
    testingDataDF=pd.read_csv(test_file, index_col=False, usecols=fields,na_filter=True )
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

    print(" ----- SILHOUETTE START -----")
    #for k in range(3, 10, 1):
    #    sscore = get_silhouette_score(X,k)
    #    print("SIL  ",k,"  ",sscore)

    #    if ( sscore > n_watch ):
    #        n_comp = k
    #        n_watch = sscore
    
    #print("   ==> clusters =", n_comp)
    n_comp = 3
    print(" ----- SILHOUETTE END -----\n")

    n_pca = 2
    n_pca_max = test_scaled_df.shape[1]
    if n_pca > n_pca_max:
        n_pca = n_pca_max
 
    sklearn_pca = PCA(n_components = n_pca)
    sklearn_pca_max = PCA(n_components = n_pca_max)

    Y_sklearn = sklearn_pca.fit_transform(X)
    Y_sklearn_max = sklearn_pca_max.fit_transform(X)
    
    # Look at PCA components
    print(" ----- PCA START -----")
    # The ordering of the fields is driven by the how they are set up in the original
    #   data file rather than the fields variable. This has been already taken care of
    print(component_names)
    #print(fields)

    # We center the data and compute the sample covariance matrix
    #X_centered = X - np.mean(X, axis=0)
    #n_samples = X.shape[0]

    #cov_matrix = np.dot(X_centered.T, X_centered) / n_samples
    #eigenvalues = sklearn_pca.explained_variance_
    #eigenvalues_max_sum = np.sum( sklearn_pca_max.explained_variance_)

    #for eigenvalue, eigenvector in zip(eigenvalues, sklearn_pca.components_):   
    #    print("eigenvalue: ",np.round(eigenvalue,5), " percent: ", np.round(eigenvalue/eigenvalues_max_sum,5)," vector: ", np.round(eigenvector,5))

    #print("             residual percent: ", np.round(1 - np.sum(eigenvalues)/eigenvalues_max_sum,5))
    print(" ----- PCA STOP -----")
  
    #  ----- TRAINING DATA -----
    # n_comp: number of clusters
    # n_pca: number of PCA dimensions
    # Y_sklearn: PCA transformed training data set

    # ----- TESTING DATA -----

    # apply test data to PCA transform
    T_sklearn = sklearn_pca.fit_transform(Y)

    kmeans=KMeans(n_clusters=n_comp)
    kmeansoutput=kmeans.fit(X)
    #kmeansoutput=kmeans.fit(Y_sklearn)
    kmeansoutput

    tds = kmeansoutput.predict(Y)
    #tds = kmeansoutput.predict(T_sklearn)

    print(tds)
    cluster_group = dict()

    for i in tds:
        if i in cluster_group:
            cluster_group[i] = cluster_group[i] + 1
        else:
            cluster_group[i] = 1

    for j in cluster_group:
        prop = np.round(cluster_group[j]/len(tds), 3)
        print("     group ", j, ": ",prop,"  ",cluster_group[j])


    plt.figure('3 Cluster K-Means')
    ax = plt.axes(projection ="3d")
    #plt.title("INTERACTIVE")
    #plt.scatter(Y_sklearn[:, 0], Y_sklearn[:, 1], c=kmeansoutput.labels_, s=7)
    #plt.scatter(T_sklearn[:, 0], T_sklearn[:, 1], c='orange', s=10,edgecolors='black')
    #plt.scatter3D(X[0], X[1], X[2],c=kmeansoutput.labels_, s=7)
    ax.scatter3D(X[0],X[1],X[2],c=kmeansoutput.labels_)
    ax.scatter3D(Y[0],Y[1],Y[2], c='orange', s=15,edgecolors='black')
    #plt.scatter(Y[0], Y[1], c='orange', s=10,edgecolors='black')
    plt.show()
main()
