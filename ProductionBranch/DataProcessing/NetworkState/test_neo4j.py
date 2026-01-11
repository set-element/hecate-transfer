# import the GraphDatabase module - the neo4j driver for Python
from neo4j import GraphDatabase

# Provide Database Credentials
uriToServer     = "bolt://localhost:7687"
usr             = "neo4j"
pwd             = "password"

# Obtain a driver instance connecting to neo4j database server
graphDB_Driver  = GraphDatabase.driver(uriToServer, auth=(usr, pwd))  

# shortest path query
cqlShorestPath      = """MATCH (p1:PERFSONAR { name: 'PNNL-perf1' }),(p2:PERFSONAR { name: 'SACR-perf1' }), path = shortestPath((p1)-[*..15]-(p2))
                      RETURN path"""

# Execute the CQL queries
with graphDB_Driver.session() as graphDB_Session:

    # Find the shortest path between two nodes..in this case two people
    shortestPath = graphDB_Session.run(cqlShorestPath)

    for record in shortestPath: 
        nodes = record["path"].nodes

        for node in nodes:
            ni = node.labels
            nn = node['name']
            print(list(ni)[0],nn)


