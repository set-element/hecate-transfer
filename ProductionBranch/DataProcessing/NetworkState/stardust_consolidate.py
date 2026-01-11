#
# Take stardust query output from sqlite database
#   and process the latency/drop/etc data
#
# src,dest,time,latency_mean,latency_sd,packet_lost,packet_reorder,packet_dupe
#
import sys
import sqlite3
from sqlite3 import Error
import numpy as np

CONN_INPUT_DATABASE="nethealth_data.db"
CONN_DATATABLE="nethealth"
CONN_DATATABLE_W="netsumhealth"

 
query_router1 = sys.argv[1]
query_router2 = sys.argv[2]


SQL1 = "SELECT * from " + CONN_DATATABLE + " WHERE src='" + query_router1 + "' AND dest='" + query_router2 + "' ORDER BY time"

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
        logging.error(e)

    return conn

def generic_search(conn, sql):
    """
    Generic search function 
    :param conn: database conn
    :param sql: fully formed SQL statement to be run on conn
    :return: results
    """

    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()

    # list object
    return rows

def insert_record(conn, flow_md):
    """
    Create a new entry into the flow_metadata table. Will overwrite table value.
    :param conn: database conn
    :param flow_md: flow md record
    :return: lastrowid
    """
    #print("INSERTING: ", flow_md)
    sql = ''' INSERT INTO netsumhealth(src,dest,time,latency_mean,latency_sd,packet_lost,packet_reorder,packet_dupe)
              VALUES(?,?,?,?,?,?,?,?) '''

    cur = conn.cursor()
    cur.execute(sql, flow_md)
    conn.commit()
    return cur.lastrowid

def main():
  conn = create_connection(CONN_INPUT_DATABASE)
  ret = generic_search(conn, SQL1)
  data_insert = list() 
  t_old = ""
  latency_set = list()
  jitter_set = list()
  n = 1
  packet_lost_sum = 0
  packet_reorder_sum = 0
  packet_dupe_sum = 0

  # src,dest,time,latency_mean,latency_sd,packet_lost,packet_reorder,packet_dupe
  for rec in ret:
    #print(rec)
    source=rec[0]
    dest = rec[1]
    t = rec[2]
    latency = abs(rec[3])
    jitter = rec[4]
    packet_lost = int(rec[5])
    packet_reorder = int(rec[6])
    packet_dupe = int(rec[7])

    if ( t == t_old):
        #print("DUPE: ", t, t_old)
        n = n + 1
        packet_lost_sum = packet_lost_sum + packet_lost
        packet_reorder_sum = packet_reorder_sum + packet_reorder
        packet_dupe_sum = packet_dupe_sum + packet_dupe

        # first time we see a duplicate t value
        if ( n == 2):
            latency_set.append(latency)
            latency_set.append(latency_old)
            jitter_set.append(jitter)
            jitter_set.append(jitter_old)
        else:
            # n > 2: every time thereafter
            latency_set.append(latency)
            jitter_set.append(jitter)
    else:
        # process the data and reset values
        if ( n > 1):
            latency = np.mean(latency_set)
            jitter = np.mean(jitter_set)
            packet_lost = packet_lost_sum
            packet_reorder = packet_reorder_sum
            packet_dupe = packet_dupe_sum 

        print(rec[0],",",rec[1],",", t,",",latency,",",jitter,",", packet_lost,",",packet_reorder,",",packet_dupe)
        data_insert.insert(0,source)
        data_insert.insert(1,dest)
        data_insert.insert(2,t)
        data_insert.insert(3,float(latency))
        data_insert.insert(4,float(jitter))
        data_insert.insert(5,int(packet_lost))
        data_insert.insert(6,int(packet_reorder))
        data_insert.insert(7,int(packet_dupe))

        #insert_record(conn,data_insert)
        data_insert.clear()
        n = 1

    t_old = t
    jitter_old = jitter
    latency_old = latency


main()





