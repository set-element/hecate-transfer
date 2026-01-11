
import torch
#import torch_geometric #needs cuda
#from torch_geometric.data import Data #needs cuda

#nodes represent sites and edges represent capacity
#assign features to edges

def plot_dataset(dataset):
    edges_raw = dataset.data.edge_index.numpy()
    edges = [(x, y) for x, y in zip(edges_raw[0, :], edges_raw[1, :])]
    labels = dataset.data.y.numpy()

    G = nx.Graph()
    G.add_nodes_from(list(range(np.max(edges_raw))))
    G.add_edges_from(edges)
    plt.subplot(111)
    options = {
                'node_size': 30,
                'width': 0.2,
    }
    nx.draw(G, with_labels=False, node_color=labels.tolist(), cmap=plt.cm.tab10, font_weight='bold', **options)
    plt.show()


if __name__ == "__main__":

    #read data
    print("reading data")
    trainingdatasetu=pd.read_csv('data/.csv', header=None)
    
    plot_dataset(trainingdataset)

   




