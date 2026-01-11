# import the GraphDatabase module - the neo4j driver for Python
from re import S
from neo4j import GraphDatabase

# latency aggregate value gotten from PS
raw_latency = 0.324
# how long a set of values do we average against? 1=no memory
latency_state = 3


# Provide Database Credentials
uriToServer     = "bolt://localhost:7687"
usr             = "neo4j"
pwd             = "password"

# Obtain a driver instance connecting to neo4j database server
graphDB_Driver  = GraphDatabase.driver(uriToServer, auth=(usr, pwd))  

# shortest path query
cqlShorestPath      = """MATCH (p1:PERFSONAR { name: 'r1-perf1' }),(p2:PERFSONAR { name: 'r3-perf1' }), path = shortestPath((p1)-[*..15]-(p2))
                      RETURN path"""

# take a properties key and update the value contained on the WAN_LINK
#   that is defined between i1 -> i2
def set_wan_property(i1, i2, name, value_old, value_new, value_counter):
    
    if ( name == "latency"):
        # use to track what bin is updated
        value_counter = value_counter + 1
        val_index = value_counter % latency_state
        # the numeric that is used by the larger system - for
        #    stateless variables this is the same as value_new
        value_real = 0
        # take the old value and parse
        val_ = value_old.split(",")
        print(value_old, val_)

        # remove end
        val_.pop()
        # add to front
        val_.insert(0, value_new)

        # don't let the default zeros mess with the values till
        #   we have enough data to work with
        if ( value_counter < latency_state):
            t_n = 0
            for n in val_:
                t_n = t_n + float(n)
            value_real = t_n/latency_state
        else:
            value_real = value_new

        # create the new string that holds the state - put in
        #  value_new since we are done with it
        value_new = str(val_[0]) + "," + str(val_[1]) + "," + str(val_[2])
        print(value_new)
        #for s in val_:
        #    if ( len(value_new) == 0):
        #        value_new = str(s)
        #    else:
        #        value_new = value_new + "," + str(s)

        # now value_new = string version of state, value_real = what external consumers of data will take for the 
        #   current state, value_counter = number of times updated
        real_name = name + "_real"
        count_name = name + "_count"
        QSTRING = "MATCH(i1:INTERFACE),(i2:INTERFACE) WHERE i1.name='" + i1 + "' AND i2.name='" + i2 + "' MERGE (i1)-[w:WAN_LINK] -> (i2) SET w." + name + "='" + str(value_new) + "',w." + count_name + "=" + str(value_counter) + ",w." + real_name + "=" + str(value_real)
        ret_val = graphDB_Session.run(QSTRING)
        return()     

    QSTRING = "MATCH(i1:INTERFACE),(i2:INTERFACE) WHERE i1.name='" + i1 + "' AND i2.name='" + i2 + "' MERGE (i1)-[w:WAN_LINK] -> (i2) SET w." + name + "=" + str(value_new)
    ret_val = graphDB_Session.run(QSTRING)
    # ret_val is of type neo4j.work.result.Result
    return()

# Execute the CQL queries
with graphDB_Driver.session() as graphDB_Session:

    # Find the shortest path between two perf sonar nodes
    shortestPath = graphDB_Session.run(cqlShorestPath)

    # there will be only one record for the shortestPath() function in the MATCH
    # if it is changed to shortestPaths() then there will be more than one record 
    #   in this loop
    for record in shortestPath: 
        nodes = record["path"].nodes
        relationships = record["path"].relationships
        router_count = 0 # number of routers in the path between the PS instances

        for node in nodes:
            ni = node.labels
            nn = node['name']
            # look to see if the label "ROUTER" is in the list of 
            #   assigned labels for this node
            if ( "ROUTER" in list(ni)):
                print("ROUTER found")
                router_count = router_count + 1

            #print(list(ni)[0],nn)
        print("ROUTERS FOUND: ", str(router_count))

        if ( router_count < 2 ):
            # why are we even here? There are no links as we define them so run away!
            exit()

        # now walk through the relationships pulled from the same shortest path
        #   loop through the WAN_LINK objects along the way and update the values 
        #   as per the appropriate fraction   
        for relat in relationships:
            if ( relat.type == 'WAN_LINK'):
                print("DATA: ", relat)
                # extract the start and end interfaces defining the WAN_LINK
                # DATA:  <Relationship id=35 nodes=(
                #         <Node id=25 labels=frozenset({'INTERFACE'}) properties={'name': 'r2i2', 'speed': 10000}>, 
                #         <Node id=26 labels=frozenset({'INTERFACE'}) properties={'name': 'r3i1', 'speed': 10000}>
                #     ) 
                #     type='WAN_LINK' properties={'name': 'r2i2->r3i1', 'loss': 3e-07, 'jitter': 0.7, 'speed': 1000, 'latency': 0.1111}>
                start_link = relat.nodes[0]['name']
                end_link = relat.nodes[1]['name']
                property_name = "latency"
                property_value_new = raw_latency/router_count
                property_value_old = relat.get(property_name)
                # if this value does not exist you get a Null which is ok
                property_value_counter = relat.get(property_name + "_count")
                set_wan_property(start_link, end_link, property_name, property_value_old, property_value_new, property_value_counter)

                #x = relat.get('jitter')
                #for i in relat:
                #    print(i,relat[i],x)