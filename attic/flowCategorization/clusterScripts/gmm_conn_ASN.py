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

class GMM:

    def __init__(self,X,number_of_sources,iterations):
        self.iterations = iterations
        self.number_of_sources = number_of_sources
        self.X = X
        self.mu = None
        self.pi = None
        self.cov = None
        self.XY = None
        
    """Define a function which runs for iterations, iterations"""
    def run(self):
        self.reg_cov = 1e-6*np.identity(len(self.X[0]))
        x,y = np.meshgrid(np.sort(self.X[:,0]),np.sort(self.X[:,1]))
        self.XY = np.array([x.flatten(),y.flatten()]).T
           
                    
        """ 1. Set the initial mu, covariance and pi values"""
        # This is a nxm matrix since we assume n sources (n Gaussians) where each has m dimensions
        self.mu = np.random.randint(min(self.X[:,0]),max(self.X[:,0]),size=(self.number_of_sources,len(self.X[0]))) 
        # We need a nxmxm covariance matrix for each source since we have m features --> We create 
        #   symmetric covariance matrices with ones on the digonal
        self.cov = np.zeros((self.number_of_sources,len(X[0]),len(X[0]))) 
        for dim in range(len(self.cov)):
            np.fill_diagonal(self.cov[dim],5)

        # Are "Fractions"
        self.pi = np.ones(self.number_of_sources)/self.number_of_sources
        # In this list we store the log likehoods per iteration and plot them in the end to check if
        #   we have converged 
        log_likelihoods = []
            
        """Plot the initial state"""    
        fig = plt.figure(figsize=(10,10))
        ax0 = fig.add_subplot(111)
        ax0.scatter(self.X[:,0],self.X[:,1])
        ax0.set_title('Initial state')
        for m,c in zip(self.mu,self.cov):
            c += self.reg_cov
            multi_normal = multivariate_normal(mean=m,cov=c)
            ax0.contour(np.sort(self.X[:,0]),np.sort(self.X[:,1]),multi_normal.pdf(self.XY).reshape(len(self.X),len(self.X)),colors='black',alpha=0.3)
            ax0.scatter(m[0],m[1],c='grey',zorder=10,s=100)
        
        for i in range(self.iterations):               

            """E Step"""
            r_ic = np.zeros((len(self.X),len(self.cov)))

            for m,co,p,r in zip(self.mu,self.cov,self.pi,range(len(r_ic[0]))):
                co+=self.reg_cov
                mn = multivariate_normal(mean=m,cov=co)
                r_ic[:,r] = p*mn.pdf(self.X)/np.sum([pi_c*multivariate_normal(mean=mu_c,cov=cov_c).pdf(X) for pi_c,mu_c,cov_c in zip(self.pi,self.mu,self.cov+self.reg_cov)],axis=0)

            """
            The above calculation of r_ic is not that obvious why I want to quickly derive what we have done above.
            First of all the nominator:
            We calculate for each source c which is defined by m,co and p for every instance x_i, the multivariate_normal.pdf() value.
            For each loop this gives us a 100x1 matrix (This value divided by the denominator is then assigned to r_ic[:,r] which is in 
            the end a 100x3 matrix).
            Second the denominator:
            What we do here is, we calculate the multivariate_normal.pdf() for every instance x_i for every source c which is defined by
            pi_c, mu_c, and cov_c and write this into a list. This gives us a 3x100 matrix where we have 100 entrances per source c.
            Now the formula wants us to add up the pdf() values given by the 3 sources for each x_i. Hence we sum up this list over axis=0.
            This gives us then a list with 100 entries.
            What we have now is FOR EACH LOOP a list with 100 entries in the nominator and a list with 100 entries in the denominator
            where each element is the pdf per class c for each instance x_i (nominator) respectively the summed pdf's of classes c for each 
            instance x_i. Consequently we can now divide the nominator by the denominator and have as result a list with 100 elements which we
            can then assign to r_ic[:,r] --> One row r per source c. In the end after we have done this for all three sources (three loops)
            and run from r==0 to r==2 we get a matrix with dimensionallity 100x3 which is exactly what we want.
            If we check the entries of r_ic we see that there mostly one element which is much larger than the other two. This is because
            every instance x_i is much closer to one of the three gaussians (that is, much more likely to come from this gaussian) than
            it is to the other two. That is practically speaing, r_ic gives us the fraction of the probability that x_i belongs to class
            c over the probability that x_i belonges to any of the classes c (Probability that x_i occurs given the 3 Gaussians).
            """

            """M Step"""

            # Calculate the new mean vector and new covariance matrices, based on the probable membership of the single x_i to classes c --> r_ic
            self.mu = []
            self.cov = []
            self.pi = []
            log_likelihood = []

            for c in range(len(r_ic[0])):
                m_c = np.sum(r_ic[:,c],axis=0)
                mu_c = (1/m_c)*np.sum(self.X*r_ic[:,c].reshape(len(self.X),1),axis=0)
                self.mu.append(mu_c)

                # Calculate the covariance matrix per source based on the new mean
                self.cov.append(((1/m_c)*np.dot((np.array(r_ic[:,c]).reshape(len(self.X),1)*(self.X-mu_c)).T,(self.X-mu_c)))+self.reg_cov)
                # Calculate pi_new which is the "fraction of points" respectively the fraction of the probability assigned to each source 
                self.pi.append(m_c/np.sum(r_ic)) # Here np.sum(r_ic) gives as result the number of instances. This is logical since we know 
                                                # that the columns of each row of r_ic adds up to 1. Since we add up all elements, we sum up all
                                                # columns per row which gives 1 and then all rows which gives then the number of instances (rows) 
                                                # in X --> Since pi_new contains the fractions of datapoints, assigned to the sources c,
                                                # The elements in pi_new must add up to 1

            
            
            """Log likelihood"""
            log_likelihoods.append(np.log(np.sum([k*multivariate_normal(self.mu[i],self.cov[j]).pdf(X) for k,i,j in zip(self.pi,range(len(self.mu)),range(len(self.cov)))])))

            

            """
            This process of E step followed by a M step is now iterated a number of n times. In the second step for instance,
            we use the calculated pi_new, mu_new and cov_new to calculate the new r_ic which are then used in the second M step
            to calculat the mu_new2 and cov_new2 and so on....
            """

        fig2 = plt.figure(figsize=(10,10))
        ax1 = fig2.add_subplot(111) 
        ax1.set_title('Log-Likelihood')
        ax1.plot(range(0,self.iterations,1),log_likelihoods)
        #plt.show()
    
    """Predict the membership of an unseen, new datapoint"""
    def predict(self,Y):
        # PLot the point onto the fittet gaussians
        fig3 = plt.figure(figsize=(10,10))
        ax2 = fig3.add_subplot(111)
        ax2.scatter(self.X[:,0],self.X[:,1])
        for m,c in zip(self.mu,self.cov):
            multi_normal = multivariate_normal(mean=m,cov=c)
            ax2.contour(np.sort(self.X[:,0]),np.sort(self.X[:,1]),multi_normal.pdf(self.XY).reshape(len(self.X),len(self.X)),colors='black',alpha=0.3)
            ax2.scatter(m[0],m[1],c='grey',zorder=10,s=100)
            ax2.set_title('Final state')
            for y in Y:
                ax2.scatter(y[0],y[1],c='orange',zorder=10,s=100)
        prediction = []        
        for m,c in zip(self.mu,self.cov):  
            #print(c)
            prediction.append(multivariate_normal(mean=m,cov=c).pdf(Y)/np.sum([multivariate_normal(mean=mean,cov=cov).pdf(Y) for mean,cov in zip(self.mu,self.cov)]))
        #plt.show()
        return prediction

def get_silhouette_score(X, k):
    model = KMeans(k, random_state=37)
    model.fit(X)
    labels = model.predict(X)
    score = silhouette_score(X, labels)
    return score
 



def main():
    #read file
    data_file=os.path.join("../rawData/global-clean3-60min.csv")
    #data_file=os.path.join("../rawData/lbnl4hour09.25.csv")
    #data_file=os.path.join("../rawData/nersc24hour09.16.csv")
    #data_file=os.path.join("../rawData/NERSC48HR100.csv")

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
    fields = ['cs_psize_ratio_norm', 'server_avg_size', 'client_avg_size', 'server_velocity','client_velocity']
    #fields = ['anti_direction_as','client_serv_size_ratio_norm','client_velocity','server_velocity','client_avg_size','server_avg_size']
    #fields = ['client_avg_size','server_avg_size','total_bytes','client_velocity','server_velocity']
    title=("Test Data Run")

    # read from opened data file and load the filtered field names into a data frame
    dataframeloaded=pd.read_csv(data_file, index_col=False, usecols=fields,na_filter=True )
    component_names=pd.read_csv(data_file, nrows=0, usecols=fields).columns.values

    if ( filterOnASN ):
        # now filter data valued from the proginal data frame and place in a new one
        dataframe_filtered = dataframeloaded.query('anti_direction_as != "0" ') 
        # then remove the column since it is not useful anymore
        dataframe_filtered = dataframe_filtered.drop(columns=['anti_direction_as'])
    else:
        dataframe_filtered = dataframeloaded

    # This section shows splitting the data based on an internal date/time field which is
    #   not always the way we want to go about doing things. Will comment out this section
    #   for now as there is a % split process below.
    """
    # Now filter the data into training and testing sets based on the date_month (or
    #  equivelant) column

    ### January data 
    JanuaryDF=dataframeloaded[dataframeloaded['date_month'].str.contains("january")]
    ### February data 
    FebruaryDF=dataframeloaded[dataframeloaded['date_month'].str.contains("february")]
    ### March data 
    MarchDF=dataframeloaded[dataframeloaded['date_month'].str.contains("march")]
    ### April data 
    AprilDF=dataframeloaded[dataframeloaded['date_month'].str.contains("april")]
    ### May data 
    MayDF=dataframeloaded[dataframeloaded['date_month'].str.contains("may")]

    trainingFrames=[JanuaryDF, FebruaryDF, MarchDF]
    trainingDataDF= JanuaryDF.append([FebruaryDF, MarchDF])#.append(MarchDF))

    testingFrames=[AprilDF, MayDF]
    testingDataDF= AprilDF
    testingDataDF= AprilDF.append([MayDF])

    trainingDataDF=trainingDataDF.reset_index()
    trainingDataDF=trainingDataDF.drop(['index'],axis=1)
    """

    # test_size   : Represents the proportion of the dataset that should be included in the test split. 
    #               The default value for this parameter is set to 0.25
    # random_state: This parameter controls the shuffling applied to the data before the split. 
    #               By defining the random state we can reproduce the same split of the data across 
    #                  multiple function calls.
    # shuffle     : This parameter indicates whether the data should be shuffled before splitting.
    trainingDataDF, testingDataDF = train_test_split(dataframe_filtered, test_size=0.50, random_state=0, shuffle=True)
    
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
    for k in range(3, 16, 1):
        sscore = get_silhouette_score(X,k)
        print("SIL  ",k,"  ",sscore)

        if ( sscore > n_watch ):
            n_comp = k
            n_watch = sscore
    
    print("   ==> clusters =", n_comp)
    print(" ----- SILHOUETTE END -----\n")

    n_pca = 3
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
    X_centered = X - np.mean(X, axis=0)
    n_samples = X.shape[0]

    cov_matrix = np.dot(X_centered.T, X_centered) / n_samples
    eigenvalues = sklearn_pca.explained_variance_
    eigenvalues_max_sum = np.sum( sklearn_pca_max.explained_variance_)

    for eigenvalue, eigenvector in zip(eigenvalues, sklearn_pca.components_):   
        print("eigenvalue: ",np.round(eigenvalue,5), " percent: ", np.round(eigenvalue/eigenvalues_max_sum,5)," vector: ", np.round(eigenvector,5))

    print("             residual percent: ", np.round(1 - np.sum(eigenvalues)/eigenvalues_max_sum,5))
    print(" ----- PCA STOP -----")
  
    #  ----- TRAINING DATA -----
    # Build the model and extract predictions and associated probabilities
    gmm = GaussianMixture(n_components=n_comp, covariance_type='full').fit(Y_sklearn)
    prediction_gmm = gmm.predict(Y_sklearn)
    probs = gmm.predict_proba(Y_sklearn)

    # Data for plotting training set
    centers = np.zeros((n_comp,n_pca))
    for i in range(n_comp):
        density = mvn(cov=gmm.covariances_[i], mean=gmm.means_[i]).logpdf(Y_sklearn)
        centers[i, :] = Y_sklearn[np.argmax(density)]

    # How good does the test data work with the train model?
    # Create a box to hold the feedback
    n_train = probs.shape[0]                 # how many elements in training set
    nd_train = np.zeros(shape=(n_train,1))   # box to hold probablility info for later
    train_outlier = np.zeros(shape=(n_train,2))
    c = 0                                    # counter for prob[k] < threshold

    # Iterate over training data for summary information
    for k in range(0,n_train-1,1):
        chk = np.max(probs[k])
        if chk < 0.50:
            c = c + 1
            train_outlier[k][0] = Y_sklearn[k,0]
            train_outlier[k][1] = Y_sklearn[k,1]
        nd_train[k] = chk

    print( "TRAIN prob average: ", np.round(np.average(nd_train),5) )
    print( "TRAIN SD: ", np.round(np.std(nd_train),5) )
    print( "TRAIN chk < .85: ", c/n_train)
    print( "TRAIN descriptive stats: ", stats.describe(nd_train) )
    # ----- END TRAIN DATA -----

    # ----- TEST DATA -----
    # apply test data to PCA transform
    T_sklearn = sklearn_pca.fit_transform(Y)

    # Build the test model and extract predictions and associated probabilities
    Tgmm = GaussianMixture(n_components=n_comp, covariance_type='full').fit(T_sklearn)
    Tprediction_gmm = Tgmm.predict(T_sklearn)
    Tprobs = Tgmm.predict_proba(T_sklearn)


    Tcenters = np.zeros((n_comp,n_pca))
    for i in range(n_comp):
        Tdensity = mvn(cov=Tgmm.covariances_[i], mean=Tgmm.means_[i]).logpdf(T_sklearn)
        Tcenters[i, :] = T_sklearn[np.argmax(Tdensity)]

    # How good does the test data work with the training model?
    # Create a box to hold the feedback data
    n_test = Tprobs.shape[0]
    nd_test = np.zeros(shape=(n_test,1))
    test_outlier = np.zeros(shape=(n_test,2))
    c = 0
    assignment_threshold = 0.75

    print("- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -")
    print("  Test outliers: prob assign < ", assignment_threshold)
    print(" Centroid      Assignment Prob                               Selection Value")

    # Track the distribution of data points across the various centroids
    centroid_distribution = dict() 

    # Run over the test data set and look at the assignment probabilities
    for k in range(0, n_test-1, 1):
        chk = np.max(Tprobs[k])

        centroid_id = Tprediction_gmm[k] 

        if ( centroid_id in centroid_distribution ):
            centroid_distribution[centroid_id] = centroid_distribution[centroid_id] + 1
        else:
            centroid_distribution[centroid_id] = 1

        # If the max assignment probablility to any of the centroids is less than 
        #   the threshold, output the information
        # print( "  ", Tprediction_gmm[k])
        if chk < assignment_threshold:
            c = c + 1
            # Test values re cluster id and related probs for data point
            #print( "  ", Tprediction_gmm[k], "  prob: ", np.round(Tprobs[k],5), "  ", np.round(chk,5) )
            test_outlier[k][0] = T_sklearn[k,0]
            test_outlier[k][1] = T_sklearn[k,1]

        nd_test[k] = chk
    print("- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -")

    print( "TEST prob average: ", np.round(np.average(nd_test ),5) )
    print( "TEST SD: ", np.round(np.std(nd_test),5) )
    print( "Train chk < ", assignment_threshold, ": ", c/n_test)
    print( "TEST descriptive stats: ", stats.describe(nd_test) )


    plt.figure(figsize = (10,8))
    plt.title = title

    trn_data = plt.scatter(Y_sklearn[:, 0], Y_sklearn[:, 1],s=50, cmap='viridis', c='blue',alpha=.2)
    test_data = plt.scatter(T_sklearn[:, 0], T_sklearn[:, 1],s=50, cmap='viridis', c='orange',alpha=.25,marker='D')

    train_out_data = plt.scatter(train_outlier[:, 0], train_outlier[:, 1],s=30, cmap='viridis', c='green',alpha=.75,marker='s')
    test_out_data = plt.scatter(test_outlier[:, 0], test_outlier[:, 1],s=30, cmap='viridis', c='red',alpha=.75,marker='D')

    trn_cent = plt.scatter(centers[:, 0], centers[:, 1],c='blue', s=100, edgecolors='black',linewidths=3, alpha=0.8)
    test_cent = plt.scatter(Tcenters[:, 0], Tcenters[:, 1],c='orange', s=100, edgecolors='black',linewidths=3, alpha=0.8, marker='D')

    plt.legend((trn_data,test_data,train_out_data,trn_cent,test_cent,test_out_data),("Train Data","Test Data","Train Outliers","Train Centroid","Test Centroid","Test Outliers"),ncol=2,labelspacing=2,loc="upper right",fontsize=12)

    plt.xlabel("PCA1")
    plt.ylabel("PCA2")
    plt.show()

    for x in range(0, n_comp):
        dist = np.sqrt((centers[x,0] - Tcenters[x,0])**2 + (centers[x,1] - Tcenters[x,1])**2 )
        count = centroid_distribution[x]
        print("Dist between test/train centroids: ",x,dist,count)

main()
