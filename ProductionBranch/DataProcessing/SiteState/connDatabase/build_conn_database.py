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

    jumbo_flow_table = """CREATE TABLE IF NOT EXISTS site_conn(
                              client_site_id text,
                              server_site_id text,
                              start_time_sec float,
                              dt float,
                              client_sysnum int,
                              server_sysnum int,
                              client_ip text,
                              client_port int,
                              server_ip text,
                              server_port text,
                              cs_data_ratio_norm float,
                              cs_psize_ratio_norm float,
                              client_velocity float,
                              client_avg_size float,
                              server_velocity float,
                              server_avg_size float,
                              total_packets int,
                              total_bytes int,
                              total_client_packets int,
                              total_client_bytes int,
                              total_server_packets int,
                              total_server_bytes int
                           ); """	

    conn = create_connection(r"site_conn.db")
    if conn is not None:
        create_table(conn, jumbo_flow_table)

    else:
        print("ERROR, dB connection failure")
