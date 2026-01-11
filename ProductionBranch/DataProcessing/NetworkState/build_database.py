import sqlite3
from sqlite3 import Error

"""
Add functionality for time based metrics. Modify names to take into consideration 
    the use of space/data volume values as well.

    space: data volume, time static
    time: f(t) characteristics such as duration etc...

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
        return conn
    except Error as e:
        print(e)

    return conn

def create_table(conn, create_table_sql):
    """ create a table from the create_table_sql statement
    :param conn: Connection object
    :param create_table_sql: a CREATE TABLE statement
    :return:
    """
    try:
        c = conn.cursor()
        c.execute(create_table_sql)
    except Error as e:
        print(e)


if __name__ == '__main__':

    # data table for direct from stardust info
    net_health_table = """CREATE TABLE IF NOT EXISTS nethealth (
                              src text,
                              dest text,
                              time text,
                              latency_mean real,
                              latency_sd real,
                              packet_lost count,
                              packet_reorder count,
                              packet_dupe count
                            );"""
       
    # data table for summarized info - average dupes etc.
    net_sumhealth_table = """CREATE TABLE IF NOT EXISTS netsumhealth(
                              src text,
                              dest text,
                              time text,
                              latency_mean real,
                              latency_sd real,
                              packet_lost count,
                              packet_reorder count,
                              packet_dupe count
                            );"""

    conn = create_connection(r"nethealth_data.db")
 
    if conn is not None:
        #create_table(conn, net_health_table)
        create_table(conn, net_sumhealth_table)

    else:
        print("ERROR, dB connection failure")
