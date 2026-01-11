import sqlite3
from sqlite3 import Error

"""
Create database tables to hold information about flow metadata, interface statistics 
    and circuit characteristics. Interface/circuit data is not cooked and is just
    there for general health reporting.

For now flow metadata and network state are different things and will not be returned
    int he same query.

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

    structured_flow_table = """CREATE TABLE IF NOT EXISTS flow_metadata (
                              src_net text,
                              dest_net text,
                              update_date count,
                              s_type1 count,
                              s_metric1 count,
                              t_type1 count,
                              t_metric1 count,
                              s_type2 count,
                              s_metric2 count,
                              t_type2 count,
                              t_metric2 count
                           ); """	

    interface_info_table = """CREATE TABLE IF NOT EXISTS interface_metadata (
                              router_id text,
                              update_date count,
                              circuit_id text,
                              interface_id text,
                              int_counters count
                           ); """	

    circuit_info_table = """CREATE TABLE IF NOT EXISTS circuit_metadata (
                              endpoint_A_id text,
                              endpoint_Z_id text,
                              update_date count,
                              circuit_id text,
                              latency count,
                              jitter count
                           ); """	


    conn = create_connection(r"hecate_data.db")

    if conn is not None:
        create_table(conn, structured_flow_table)
        create_table(conn, interface_info_table)
        create_table(conn, circuit_info_table)

    else:
        print("ERROR, dB connection failure")
