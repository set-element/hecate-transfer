# script to generate graph database from CSV files
#

from neo4j import GraphDatabase

class Neo4jConnection:
    
    def __init__(self, uri, user, pwd):
        self.__uri = uri
        self.__user = user
        self.__pwd = pwd
        self.__driver = None
        try:
            self.__driver = GraphDatabase.driver(self.__uri, auth=(self.__user, self.__pwd))
        except Exception as e:
            print("Failed to create the driver:", e)
        
    def close(self):
        if self.__driver is not None:
            self.__driver.close()
        
    def query(self, query, db=None):
        assert self.__driver is not None, "Driver not initialized!"
        session = None
        response = None
        try: 
            session = self.__driver.session(database=db) if db is not None else self.__driver.session() 
            response = list(session.run(query))
        except Exception as e:
            print("Query failed:", e)
        finally: 
            if session is not None:
                session.close()
        return response


# create the database object
conn = Neo4jConnection(uri="bolt://localhost:7687", user="neo4j", pwd="password")
conn.query("CREATE OR REPLACE DATABASE E6topology")

# fill it with routers
query_string = '''
USING PERIODIC COMMIT 500
LOAD CSV WITH HEADERS FROM
'file:///Users/scampbell/Projects/HECATE/hecate/ProductionBranch/DataProcessing/NetworkState/ROUTERS.csv'
AS line FIELDTERMINATOR ','
CREATE (:Router {id: line.name, class: "router", name:line.name})
'''

conn.query(query_string, db='E6topology')

# add perfsonar nodes
query_string = '''
USING PERIODIC COMMIT 500
LOAD CSV WITH HEADERS FROM
'file:///Users/scampbell/Projects/HECATE/hecate/ProductionBranch/DataProcessing/NetworkState/PERFSONAR.csv'
AS line FIELDTERMINATOR ','
CREATE (:perfSonar {id: line.name, class: "perfSonar", name:line.name, uplink:line.router})
'''

conn.query(query_string, db='E6topology')

# connect the routers
query_string = '''
USING PERIODIC COMMIT 500
LOAD CSV WITH HEADERS FROM
'file:///Users/scampbell/Projects/HECATE/hecate/ProductionBranch/DataProcessing/NetworkState/WAN_EDGES_TEST.csv'
AS line FIELDTERMINATOR ','
MATCH (r1:Router {name: line.router1}),(r2:Router {name: line.router2})
CREATE (r1)-[:Link {capacity:line.bandwidth}]->(r2)
CREATE (r2)-[:Link {capacity:line.bandwidth}]->(r1)
'''

conn.query(query_string, db='E6topology')

# connect perfsonar nodes to the routers

query_string = '''
USING PERIODIC COMMIT 500
LOAD CSV WITH HEADERS FROM
'file:///Users/scampbell/Projects/HECATE/hecate/ProductionBranch/DataProcessing/NetworkState/PERFSONAR.csv'
AS line FIELDTERMINATOR ','
MATCH (r1:Router {name: line.router}),(p1:perfSonar {name: line.name})
CREATE (r1)-[:Link {capacity:"10G"}]->(p1)
CREATE (p1)-[:Link {capacity:"10G"}]->(r1)
'''

conn.query(query_string, db='E6topology')

# now add sites
print("Running Site insert")
query_string = '''
USING PERIODIC COMMIT 500
LOAD CSV WITH HEADERS FROM
'file:///Users/scampbell/Projects/HECATE/hecate/ProductionBranch/DataProcessing/NetworkState/SITE2ROUTER.csv'
AS line FIELDTERMINATOR ','
CREATE (:Site {id: line.name, class: "Site", name:line.name, uplink:line.router})

'''

conn.query(query_string, db='E6topology')

# connect sites to the routers

query_string = '''
USING PERIODIC COMMIT 500
LOAD CSV WITH HEADERS FROM
'file:///Users/scampbell/Projects/HECATE/hecate/ProductionBranch/DataProcessing/NetworkState/SITE2ROUTER.csv'
AS line FIELDTERMINATOR ','
MATCH (r1:Router {name: line.router}),(s1:Site {name: line.name})
CREATE (r1)-[:Link {capacity:"XG"}]->(s1)
CREATE (s1)-[:Link {capacity:"XG"}]->(r1)
'''

conn.query(query_string, db='E6topology')
