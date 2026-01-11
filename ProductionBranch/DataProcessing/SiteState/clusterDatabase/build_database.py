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

    jumbo_flow_table = """CREATE TABLE IF NOT EXISTS flow_metadata (
                              src_net text,
                              dest_net text,
                              type1 count,
                              weight1 count,
                              type2 count,
                              weight2 count,
                              update_date text,
                              insert_date text,
                              server_site text,
                              client_site text
                            );"""
        
    #jumbo_flow_table = """CREATE TABLE IF NOT EXISTS flow_metadata (
    #                          src_net text,
    #                          dest_net text,
    #                          s_type1 count,
    #                          s_metric1 count,
    #                          s_type2 count,
    #                          s_metric2 count,
    #                          t_type1 count,
    #                          t_metric1 count,
    #                          t_type2 count,
    #                          t_metric2 count,
    #                          update_date text
    #                       ); """	

    conn = create_connection(r"hecate_data.db")
    if conn is not None:
        create_table(conn, jumbo_flow_table)

    else:
        print("ERROR, dB connection failure")
